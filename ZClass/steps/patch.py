"""工具步骤：UU 加速器、Timeshift 升级前快照、按事务卸载、更新 ArchInit。"""
import json
import os
import re
import shlex
import sys

from ..config import HOME, ROOT_DIR, USER
from ..model import CANCELLED
from ..picker import Picker
from ..shell import Shell
from ..status import Status
from ..taskview import TaskView

TIMESHIFT_CONFIG = "/etc/archinit/timeshift-upgrade.conf"
TIMESHIFT_HOOK = "/etc/pacman.d/hooks/00-timeshift-pre-upgrade.hook"
TIMESHIFT_SCRIPT = "/usr/local/bin/archinit-timeshift-pre-upgrade"
SYSTEM_APP_DIR = "/usr/share/applications"
USER_APP_DIR = os.path.join(HOME, ".local/share/applications")
PACMAN_TXN_SCRIPT = os.path.join(ROOT_DIR, "tools", "pacman-txn.py")
PKGTRACK_SRC = os.path.join(ROOT_DIR, "tools", "archinit-pkgtrack.py")
PKGTRACK_BIN = "/usr/local/bin/archinit-pkgtrack"
PKGTRACK_PRE_HOOK = "/etc/pacman.d/hooks/00-archinit-pkgtrack-pre.hook"
PKGTRACK_POST_HOOK = "/etc/pacman.d/hooks/99-archinit-pkgtrack-post.hook"
PKGTRACK_LEDGER_DIR = "/var/lib/archinit-pkgtrack"
PKGTRACK_PRE_HOOK_CONTENT = """[Trigger]
Operation = Install
Operation = Upgrade
Operation = Remove
Type = Package
Target = *

[Action]
Depends = python
Description = Recording package transaction (ArchInit pre)
When = PreTransaction
Exec = /usr/local/bin/archinit-pkgtrack pre
"""
PKGTRACK_POST_HOOK_CONTENT = """[Trigger]
Operation = Install
Operation = Upgrade
Operation = Remove
Type = Package
Target = *

[Action]
Depends = python
Description = Recording package transaction (ArchInit post)
When = PostTransaction
Exec = /usr/local/bin/archinit-pkgtrack post
"""
LAUNCHER_MARKER = "# Managed by ArchInit — hidden dependency launcher entry"
TIMESHIFT_DEFAULTS = {
    "ENABLED": "1",
    "DEDUP_WINDOW_MINUTES": "30",
    "MAX_SNAPSHOTS": "5",
    "SNAPSHOT_COMMENT": "ArchInit pre-upgrade",
    "SNAPSHOT_TAG": "O",
    "TIMESHIFT_BIN": "/usr/bin/timeshift",
    "TIMESHIFT_EXTRA_ARGS": "",
}
TIMESHIFT_SCRIPT_CONTENT = r"""#!/bin/sh
# Managed by ArchInit — create a Timeshift snapshot before pacman/yay upgrades.
export PATH="/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
export HOME="/root"
set -u

CONFIG=/etc/archinit/timeshift-upgrade.conf
[ -r "$CONFIG" ] && . "$CONFIG"

ENABLED=${ENABLED:-1}
[ "$ENABLED" = "1" ] || exit 0

WINDOW_MINUTES=${DEDUP_WINDOW_MINUTES:-30}
MAX_SNAPSHOTS=${MAX_SNAPSHOTS:-5}
COMMENT_PREFIX=${SNAPSHOT_COMMENT:-ArchInit pre-upgrade}
SNAPSHOT_TAG=${SNAPSHOT_TAG:-O}
TS_BIN=${TIMESHIFT_BIN:-/usr/bin/timeshift}
EXTRA_ARGS=${TIMESHIFT_EXTRA_ARGS:-}

case "$MAX_SNAPSHOTS" in ''|*[!0-9]*) MAX_SNAPSHOTS=5 ;; esac
[ "$MAX_SNAPSHOTS" -ge 3 ] || MAX_SNAPSHOTS=3

LOCK=/run/archinit-timeshift-pre-upgrade.lock
LAST=/run/archinit-timeshift-pre-upgrade.last

[ -x "$TS_BIN" ] || { echo "archinit-timeshift: $TS_BIN not found" >&2; exit 1; }

exec 9>"$LOCK"
if ! flock -n 9; then
    echo "archinit-timeshift: another snapshot is already running, skipping"
    exit 0
fi

now=$(date +%s)
if [ -r "$LAST" ]; then
    last=$(cat "$LAST" 2>/dev/null || echo 0)
    case "$last" in ''|*[!0-9]*) last=0 ;; esac
    if [ "$last" -gt 0 ] && [ $((now - last)) -lt $((WINDOW_MINUTES * 60)) ]; then
        echo "archinit-timeshift: duplicate snapshot skipped (within ${WINDOW_MINUTES}m)"
        exit 0
    fi
fi

prune_old_snapshots() {
    list_names() {
        "$TS_BIN" --list 2>/dev/null | grep -F -- "$COMMENT_PREFIX" | \
            grep -oE '[0-9]{4}-[0-9]{2}-[0-9]{2}_[0-9]{2}-[0-9]{2}-[0-9]{2}' | sort -u
    }

    names=$(list_names)
    count=$(printf '%s\n' "$names" | grep -c '[0-9]' || true)
    while [ "$count" -gt "$MAX_SNAPSHOTS" ]; do
        oldest=$(printf '%s\n' "$names" | head -n 1)
        [ -n "$oldest" ] || break
        if "$TS_BIN" --delete --snapshot "$oldest" --scripted; then
            echo "archinit-timeshift: removed oldest snapshot: $oldest"
        else
            echo "archinit-timeshift: failed to remove old snapshot: $oldest" >&2
            break
        fi
        names=$(list_names)
        count=$(printf '%s\n' "$names" | grep -c '[0-9]' || true)
    done
}

comment="$COMMENT_PREFIX $(date '+%Y-%m-%d %H:%M:%S')"
# shellcheck disable=SC2086
if "$TS_BIN" --create --comments "$comment" --tags "$SNAPSHOT_TAG" --scripted $EXTRA_ARGS; then
    printf '%s\n' "$now" > "$LAST"
    echo "archinit-timeshift: snapshot created: $comment"
    prune_old_snapshots
    exit 0
fi

echo "archinit-timeshift: snapshot failed (aborting update via AbortOnFail)" >&2
exit 1
"""
TIMESHIFT_HOOK_CONTENT = """[Trigger]
Operation = Upgrade
Type = Package
Target = *

[Action]
Description = Creating Timeshift snapshot before upgrade...
When = PreTransaction
Exec = /usr/local/bin/archinit-timeshift-pre-upgrade
AbortOnFail
"""


def _render_ts_config(cfg):
    lines = [
        "# Managed by ArchInit — Timeshift pre-upgrade snapshot settings",
        "# 修改后下次 pacman/yay 升级触发 hook 时生效",
        f"ENABLED={cfg['ENABLED']}",
        f"DEDUP_WINDOW_MINUTES={cfg['DEDUP_WINDOW_MINUTES']}",
        f"MAX_SNAPSHOTS={cfg['MAX_SNAPSHOTS']}",
        f"SNAPSHOT_COMMENT={shlex.quote(cfg['SNAPSHOT_COMMENT'])}",
        f"SNAPSHOT_TAG={cfg['SNAPSHOT_TAG']}",
        f"TIMESHIFT_BIN={shlex.quote(cfg['TIMESHIFT_BIN'])}",
        f"TIMESHIFT_EXTRA_ARGS={shlex.quote(cfg['TIMESHIFT_EXTRA_ARGS'])}",
        "",
    ]
    return "\n".join(lines)


def _read_ts_config():
    ok, cur = Shell.sudo_capture(f"cat {shlex.quote(TIMESHIFT_CONFIG)}")
    cfg = dict(TIMESHIFT_DEFAULTS)
    if not ok:
        return cfg
    for line in cur.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        if key not in cfg:
            continue
        try:
            parts = shlex.split(val)
        except ValueError:
            parts = [val.strip()]
        cfg[key] = parts[0] if parts else ""
    return cfg


def _write_ts_config(cfg):
    ok, out = Shell.sudo("mkdir -p /etc/archinit")
    if not ok:
        return False, Shell.brief(out)
    Shell.sudo_write(TIMESHIFT_CONFIG, _render_ts_config(cfg))
    Shell.sudo(f"chmod 644 {shlex.quote(TIMESHIFT_CONFIG)}")
    ok, cur = Shell.sudo_capture(f"cat {shlex.quote(TIMESHIFT_CONFIG)}")
    if not ok or "DEDUP_WINDOW_MINUTES=" not in cur:
        return False, "配置写入校验失败 / config not written"
    return True, ""


def _write_ts_script():
    ok, out = Shell.sudo("mkdir -p /usr/local/bin")
    if not ok:
        return False, Shell.brief(out)
    Shell.sudo_write(TIMESHIFT_SCRIPT, TIMESHIFT_SCRIPT_CONTENT)
    ok, out = Shell.sudo(f"chmod 755 {shlex.quote(TIMESHIFT_SCRIPT)}")
    if not ok:
        return False, Shell.brief(out)
    ok, out = Shell.sudo_capture(f"sh -n {shlex.quote(TIMESHIFT_SCRIPT)}")
    if not ok:
        return False, Shell.brief(out)
    return True, ""


def _pkgtrack_enabled():
    return (os.path.isfile(PKGTRACK_BIN) and os.access(PKGTRACK_BIN, os.X_OK)
            and os.path.isfile(PKGTRACK_PRE_HOOK)
            and os.path.isfile(PKGTRACK_POST_HOOK))


def _pacman_txn_json(args):
    """调用 tools/pacman-txn.py 的 JSON 接口，返回 (data, error)。"""
    if not os.path.isfile(PACMAN_TXN_SCRIPT):
        return None, f"找不到工具脚本 / helper not found: {PACMAN_TXN_SCRIPT}"
    python = sys.executable or "python3"
    cmd = " ".join(shlex.quote(str(x)) for x in (python, PACMAN_TXN_SCRIPT, *args))
    rc, out = Shell.capture_all(cmd)
    try:
        return json.loads(out), ""
    except (TypeError, ValueError):
        return None, out.strip() or f"工具执行失败 / helper failed (rc={rc})"


def _timeshift_snapshots(ts_bin):
    ok, out = Shell.sudo_capture(f"{shlex.quote(ts_bin)} --list")
    if not ok:
        return [], out
    snaps = []
    for line in out.splitlines():
        m = re.search(r"(\d{4}-\d{2}-\d{2}_\d{2}-\d{2}-\d{2})\s+(\S*)\s*(.*)$", line)
        if m:
            name, tags, desc = m.group(1), m.group(2), m.group(3).strip()
            snaps.append((name, " ".join(x for x in (tags, desc) if x)))
    return snaps, out


def _desktop_files(root):
    if not os.path.isdir(root):
        return []
    found = []
    for dirpath, _dirnames, filenames in os.walk(root):
        for name in sorted(filenames):
            if name.endswith(".desktop"):
                found.append(os.path.join(dirpath, name))
    return sorted(found)


def _desktop_field(path, key):
    section = ""
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            for line in f:
                s = line.strip()
                if s.startswith("[") and s.endswith("]"):
                    section = s
                    continue
                if section == "[Desktop Entry]" and s.startswith(key + "="):
                    return s.split("=", 1)[1].strip()
    except OSError:
        return ""
    return ""


def _is_hidden_override(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.readline().strip() == LAUNCHER_MARKER
    except OSError:
        return False


def _hidden_override_paths():
    return [path for path in _desktop_files(USER_APP_DIR)
            if _is_hidden_override(path)]


def _launcher_candidates():
    """列出可由本步骤隐藏的启动项：[(源文件, 用户覆盖目标, 所属包, 名称)]。"""
    deps = {line.strip() for line in
            Shell.capture("pacman -Qdq 2>/dev/null").splitlines() if line.strip()}
    if not deps:
        return [], "无法获取依赖包列表 / failed to query dependency packages"
    out = []
    seen = set()
    for src in _desktop_files(SYSTEM_APP_DIR):
        if (_desktop_field(src, "NoDisplay").lower() == "true"
                or _desktop_field(src, "Hidden").lower() == "true"):
            continue
        owners = {
            line.strip()
            for line in Shell.capture(
                f"pacman -Qoq {shlex.quote(src)} 2>/dev/null").splitlines()
            if line.strip()
        }
        # 多属主时 pacman 会输出多行；只有所有属主都是依赖包才算候选，
        # 避免把显式安装包的文件一并隐藏
        if not owners or not owners.issubset(deps):
            continue
        rel = os.path.relpath(src, SYSTEM_APP_DIR)
        target = os.path.join(USER_APP_DIR, rel)
        if target in seen:
            continue
        if os.path.exists(target) and not _is_hidden_override(target):
            # 用户自己的覆盖文件或其它步骤写入的（如 Nautilus），保留
            continue
        seen.add(target)
        name = (_desktop_field(src, "Name")
                or os.path.splitext(os.path.basename(src))[0])
        out.append((src, target, ", ".join(sorted(owners)), name))
    return out, ""


def _hidden_override_content(original):
    lines = [LAUNCHER_MARKER]
    inserted = False
    for line in original.splitlines():
        if line.strip().startswith("NoDisplay="):
            continue
        lines.append(line)
        if not inserted and line.strip() == "[Desktop Entry]":
            lines.append("NoDisplay=true")
            inserted = True
    if not inserted:
        lines.insert(1, "NoDisplay=true")
    return "\n".join(lines) + "\n"


def _refresh_desktop_db():
    if Shell.which("update-desktop-database") and os.path.isdir(USER_APP_DIR):
        Shell.capture_all(
            f"update-desktop-database {shlex.quote(USER_APP_DIR)} 2>/dev/null || true")


def _remove_hidden_overrides():
    removed = 0
    for path in _hidden_override_paths():
        try:
            os.remove(path)
            removed += 1
        except OSError:
            pass
    if os.path.isdir(USER_APP_DIR):
        for dirpath, _dirnames, _filenames in os.walk(USER_APP_DIR, topdown=False):
            if os.path.abspath(dirpath) == os.path.abspath(USER_APP_DIR):
                continue
            try:
                os.rmdir(dirpath)
            except OSError:
                pass
        _refresh_desktop_db()
    return removed


class PatchSteps:
    # ── UU 加速器 ──
    @classmethod
    def uu(cls):
        state = {"exit_ok": True}

        def make_dir():
            ok, out = Shell.sudo("mkdir -p /home/deck")
            if not ok:
                return False, Shell.brief(out)
            return Shell.sudo(f"chown {shlex.quote(USER)} /home/deck")

        def install():
            # 官方脚本可能要求交互，放到独立 pty 里跑（保证有控制终端）
            with TaskView.terminal():
                ok = Shell.run_in_tty("curl -s uudeck.com | sudo bash")
            # 最后一步是手机扫码，脚本退出码不能可靠判断是否安装成功；
            # 这里不把非 0 退出当成安装失败，下面用状态行提示用户以扫码结果为准。
            state["exit_ok"] = ok
            return True

        ok = TaskView.run("辅助工具 · UU 加速器 / UU Accelerator", [
            ("创建 /home/deck 并授权 / create & chown", make_dir),
            ("下载并运行官方安装脚本（最后一步扫码）/ run installer (QR)", install),
        ])
        if ok:
            if state["exit_ok"]:
                Status.set("✅ UU 安装脚本已执行完成（最后一步请在手机端扫码确认）/ "
                           "script finished — confirm via QR flow")
            else:
                Status.set("ℹ️ UU 安装脚本已结束（退出码非 0，最后一步需扫码；"
                           "请以脚本提示/手机端为准）/ script ended — check QR flow")
        else:
            Status.set("❌ UU 加速器安装步骤未完成 / install step failed")
        return ok

    # ── Timeshift 升级前快照 ──
    @classmethod
    def timeshift(cls):
        root_fs = Shell.capture("findmnt -n -o FSTYPE / 2>/dev/null").strip()
        installed = Shell.ok(f"test -e {shlex.quote(TIMESHIFT_HOOK)}")
        rows = [
            ("启用 / Enable", "安装 pacman hook（含 AbortOnFail）与升级前快照脚本"),
            ("停用 / Disable", "删除 hook、脚本与配置"),
            ("修改参数 / Configure", "去重时间窗口 / 快照数量上限 / 备注前缀 / 快照标签"),
            ("恢复快照 / Restore snapshot", "选择已有快照并恢复（完成后建议重启）"),
        ]
        subtitle = (f"当前状态 / Current: {'已启用 / enabled' if installed else '未启用 / disabled'}"
                    f" · 根文件系统 / Root FS: {root_fs or 'unknown'}")
        idx = Picker.choose(
            "Timeshift 升级前快照 / Timeshift Pre-Upgrade Snapshot", rows,
            initial=0, subtitle=subtitle, show_filter=False,
            notice="⚠️ Btrfs 优先：rsync 模式快照较慢，会阻塞 pacman/yay 升级 / "
                   "Btrfs preferred — rsync snapshots are slow and block upgrades")
        if not isinstance(idx, int):
            return CANCELLED

        if idx == 0:
            def install_timeshift():
                pkgs = "timeshift"
                if root_fs == "btrfs":
                    pkgs += " btrfs-progs"
                return Shell.pacman(pkgs)

            def enable_config():
                cfg = _read_ts_config()
                cfg["ENABLED"] = "1"
                return _write_ts_config(cfg)

            def write_script():
                return _write_ts_script()

            def write_hook():
                ok, out = Shell.sudo("mkdir -p /etc/pacman.d/hooks")
                if not ok:
                    return False, Shell.brief(out)
                Shell.sudo_write(TIMESHIFT_HOOK, TIMESHIFT_HOOK_CONTENT)
                ok, out = Shell.sudo(f"chmod 644 {shlex.quote(TIMESHIFT_HOOK)}")
                if not ok:
                    return False, Shell.brief(out)
                return True

            def verify():
                ok, hook = Shell.sudo_capture(f"cat {shlex.quote(TIMESHIFT_HOOK)}")
                if not ok or "AbortOnFail" not in hook or "When = PreTransaction" not in hook:
                    return False, "hook 校验失败 / hook verification failed"
                ok, script = Shell.sudo_capture(f"cat {shlex.quote(TIMESHIFT_SCRIPT)}")
                if not ok or "flock" not in script:
                    return False, "脚本校验失败 / script verification failed"
                ok, _ = Shell.sudo_capture(f"test -x {shlex.quote(TIMESHIFT_SCRIPT)}")
                if not ok:
                    return False, "脚本不可执行 / script not executable"
                return True

            ok = TaskView.run("辅助工具 · Timeshift 升级前快照 / Timeshift Pre-Upgrade", [
                ("安装 timeshift（Btrfs 模式附带 btrfs-progs）/ install packages",
                 install_timeshift),
                ("写入/启用配置 /etc/archinit/timeshift-upgrade.conf", enable_config),
                ("写入快照脚本 /usr/local/bin/archinit-timeshift-pre-upgrade", write_script),
                ("写入 pacman hook（AbortOnFail）/ write hook", write_hook),
                ("校验 / verify", verify),
            ])
            if ok:
                fs_note = ("Btrfs rootfs" if root_fs == "btrfs"
                           else f"rootfs={root_fs or 'unknown'}（rsync 模式可能阻塞升级 / "
                                "may block upgrades）")
                Status.set(f"✅ Timeshift 升级前快照已启用（{fs_note}）/ enabled")
            else:
                Status.set("❌ 启用 Timeshift 升级前快照失败 / failed")
            return ok

        if idx == 1:
            def remove_files():
                for path in (TIMESHIFT_HOOK, TIMESHIFT_SCRIPT):
                    ok, out = Shell.sudo(f"rm -f {shlex.quote(path)}")
                    if not ok:
                        return False, Shell.brief(out)
                Shell.sudo(
                    f"rm -f {shlex.quote(TIMESHIFT_CONFIG)} "
                    "/run/archinit-timeshift-pre-upgrade.last "
                    "/run/archinit-timeshift-pre-upgrade.lock")
                Shell.sudo("rmdir /etc/archinit 2>/dev/null || true")
                return True

            def verify_removed():
                for path in (TIMESHIFT_HOOK, TIMESHIFT_SCRIPT, TIMESHIFT_CONFIG):
                    if Shell.ok(f"test -e {shlex.quote(path)}"):
                        return False, f"仍存在 / still exists: {path}"
                return True

            ok = TaskView.run("辅助工具 · Timeshift 升级前快照 / Timeshift Pre-Upgrade", [
                ("删除 hook、脚本与配置 / remove hook, script & config", remove_files),
                ("校验已恢复原样 / verify removal", verify_removed),
            ])
            Status.set("✅ Timeshift 升级前快照已停用并删除 / disabled" if ok
                       else "❌ 停用 Timeshift 升级前快照失败 / failed")
            return ok

        if idx == 3:
            ts_bin = _read_ts_config()["TIMESHIFT_BIN"]
            if not Shell.ok(f"test -x {shlex.quote(ts_bin)}"):
                Picker.message("Timeshift 恢复快照 / Restore Snapshot", [
                    "未安装 Timeshift，请先选择「启用」。",
                    f"找不到可执行文件：{ts_bin}",
                ])
                return CANCELLED
            snaps, raw = _timeshift_snapshots(ts_bin)
            if not snaps:
                lines = ["未找到可恢复的快照。"]
                if not raw.strip():
                    lines.append("请确认 Timeshift 已配置好快照设备/模式。")
                Picker.message("Timeshift 恢复快照 / Restore Snapshot", lines)
                return CANCELLED
            idx2 = Picker.choose(
                "选择要恢复的快照 / Choose snapshot to restore", snaps,
                initial=0, subtitle=f"共 {len(snaps)} 个快照 / {len(snaps)} snapshot(s)")
            if not isinstance(idx2, int):
                return CANCELLED
            snap_name, snap_desc = snaps[idx2]
            root_dev = Shell.capture("findmnt -n -o SOURCE / 2>/dev/null").strip()
            if "[" in root_dev:
                root_dev = root_dev.split("[", 1)[0]
            ci = Picker.choose(
                "确认恢复快照 / Confirm restore", [
                    ("确认恢复 / Restore", "恢复会覆盖当前系统文件，完成后建议重启"),
                    ("取消 / Cancel", ""),
                ],
                initial=1, show_filter=False,
                subtitle=f"快照 / Snapshot: {snap_name}  {snap_desc}  ·  "
                         f"目标设备 / Target: {root_dev or 'auto'}")
            if ci != 0:
                return CANCELLED

            def restore_snapshot():
                cmd = (f"{shlex.quote(ts_bin)} --restore --snapshot {shlex.quote(snap_name)} "
                       "--scripted --skip-grub")
                if root_dev.startswith("/dev/"):
                    cmd += f" --target {shlex.quote(root_dev)}"
                ok, out = Shell.sudo(cmd)
                if not ok:
                    return False, Shell.brief(out)
                return True

            def clear_restored_lock():
                Shell.clear_stale_pacman_lock()
                return True

            ok = TaskView.run("辅助工具 · Timeshift 恢复快照 / Restore Snapshot", [
                (f"恢复快照 {snap_name} / restore snapshot", restore_snapshot),
                ("清理恢复带回的 pacman 锁 / clear restored pacman lock", clear_restored_lock),
            ])
            Status.set("✅ 快照恢复完成，建议立即重启 / restored — reboot recommended" if ok
                       else "❌ 快照恢复失败 / restore failed")
            return ok

        cfg = _read_ts_config()

        notice = ""
        while True:
            res = Picker.prompt(
                "去重时间窗口（分钟）/ Dedup window (minutes)",
                initial=cfg["DEDUP_WINDOW_MINUTES"], notice=notice,
                subtitle="同一时间窗口内不重复创建快照（0 = 不去重）/ "
                         "skip duplicate snapshots within this window (0 = no dedup)")
            if res is None:
                return CANCELLED
            res = res.strip()
            if res.isdigit():
                cfg["DEDUP_WINDOW_MINUTES"] = res
                break
            notice = "⚠️ 请输入非负整数 / enter a non-negative integer"

        notice = ""
        while True:
            res = Picker.prompt(
                "快照数量上限 / Max snapshots",
                initial=cfg["MAX_SNAPSHOTS"], notice=notice,
                subtitle="只统计本工具创建的快照（按备注前缀匹配），超出后删除最旧的（最小 3）/ "
                         "counts only snapshots matching the comment prefix; oldest removed when exceeded (min 3)")
            if res is None:
                return CANCELLED
            res = res.strip()
            if res.isdigit() and int(res) >= 3:
                cfg["MAX_SNAPSHOTS"] = str(int(res))
                break
            notice = "⚠️ 请输入不小于 3 的整数 / enter an integer >= 3"

        notice = ""
        while True:
            res = Picker.prompt(
                "快照备注前缀 / Snapshot comment prefix",
                initial=cfg["SNAPSHOT_COMMENT"], notice=notice,
                subtitle="会自动追加时间；不能为空 / timestamp is appended automatically; must not be empty")
            if res is None:
                return CANCELLED
            res = res.strip()
            if res:
                cfg["SNAPSHOT_COMMENT"] = res
                break
            notice = "⚠️ 备注不能为空 / comment must not be empty"

        notice = ""
        while True:
            res = Picker.prompt(
                "快照标签 / Snapshot tag (O/B/H/D/W/M)",
                initial=cfg["SNAPSHOT_TAG"], notice=notice,
                subtitle="O=按需 / B=启动 / H=每小时 / D=每日 / W=每周 / M=每月 / "
                         "on-demand, boot, hourly, daily, weekly, monthly")
            if res is None:
                return CANCELLED
            res = res.strip().upper()
            if res in ("O", "B", "H", "D", "W", "M"):
                cfg["SNAPSHOT_TAG"] = res
                break
            notice = "⚠️ 标签只能是 O/B/H/D/W/M / tag must be one of O/B/H/D/W/M"

        ok, msg = _write_ts_config(cfg)
        if ok and Shell.ok(f"test -e {shlex.quote(TIMESHIFT_SCRIPT)}"):
            ok, msg = _write_ts_script()
        if ok:
            Status.set(
                f"✅ Timeshift 快照参数已保存（窗口 {cfg['DEDUP_WINDOW_MINUTES']} 分钟，"
                f"上限 {cfg['MAX_SNAPSHOTS']} 个，标签 {cfg['SNAPSHOT_TAG']}）/ saved")
        else:
            Status.set(f"❌ 保存参数失败 / failed: {msg}")
        return ok

    # ── 软件包事务跟踪与卸载 ──
    @classmethod
    def uninstall_by_txn(cls):
        title = "软件包事务跟踪与卸载 / Package Transaction Tracking & Uninstall"
        txns, err = _pacman_txn_json(["list", "--all", "--json"])
        if err or not isinstance(txns, list):
            Picker.message(title, ["无法读取 pacman 日志 / cannot read pacman log:", err or "未知错误"])
            return CANCELLED

        tracking = _pkgtrack_enabled()
        menu = Picker.choose(
            title, [
                ("按安装事务卸载软件包 / Uninstall by Transaction",
                 f"{len(txns)} 个历史安装事务"),
                ("查看卸载记录 / View Removal History",
                 "按事务查看历史上卸载了哪些包"),
                ("停用自动跟踪 / Disable auto tracking" if tracking
                 else "启用自动跟踪 / Enable auto tracking",
                 "移除 hook 与跟踪脚本（保留已有账本）" if tracking
                 else "每次 pacman/yay 事务自动记录安装/升级/移除"),
            ],
            initial=0, show_filter=False,
            subtitle=f"自动跟踪 / Tracking: {'已启用 / enabled' if tracking else '未启用 / disabled'}",
            notice=("✅ 已启用自动跟踪：之后的事务会写入 /var/lib/archinit-pkgtrack/"
                    if tracking else
                    "⚠️ 未启用自动跟踪：目前只读取 pacman.log；建议先启用，避免日志轮转后丢失记录"),
        )
        if not isinstance(menu, int):
            return CANCELLED

        if menu == 1:
            history, err = _pacman_txn_json(["removed", "--all", "--json"])
            if err or not isinstance(history, list):
                Picker.message(title, ["无法读取卸载记录 / cannot read removal history:", err or "未知错误"])
                return CANCELLED
            if not history:
                Picker.message(title, ["没有找到卸载事务记录。"])
                return CANCELLED
            hist_rows = []
            for t in history:
                when = str(t.get("time", "")).replace("T", " ")[:19]
                removed = t.get("removed") or []
                command = " ".join(str(t.get("command") or "").split())
                if len(command) > 80:
                    command = command[:79] + "…"
                hist_rows.append((f"{when}  {len(removed)} 个已卸载", command or "-"))
            idx = Picker.choose(
                "卸载记录 / Removal History", hist_rows, initial=0,
                subtitle="按时间倒序（最新在前）· 输入过滤 · Enter 查看卸载的包 · Esc 返回",
            )
            if not isinstance(idx, int):
                return CANCELLED
            t = history[idx]
            removed = t.get("removed") or []
            when = str(t.get("time", "")).replace("T", " ")[:19]
            Picker.choose(
                "已卸载的包 / Removed Packages",
                [(p, "") for p in removed], initial=0,
                subtitle=f"#{t.get('id')} · {when} · 共 {len(removed)} 个包",
            )
            Status.set(f"ℹ️ 已查看卸载记录（{when}，{len(removed)} 个包）/ history viewed")
            return True

        if menu == 2:
            if tracking:
                def disable_tracking():
                    for path in (PKGTRACK_PRE_HOOK, PKGTRACK_POST_HOOK, PKGTRACK_BIN):
                        ok, out = Shell.sudo(f"rm -f {shlex.quote(path)}")
                        if not ok:
                            return False, Shell.brief(out)
                    return True

                def verify_disabled():
                    for path in (PKGTRACK_PRE_HOOK, PKGTRACK_POST_HOOK, PKGTRACK_BIN):
                        if Shell.ok(f"test -e {shlex.quote(path)}"):
                            return False, f"仍存在 / still exists: {path}"
                    return True

                ok = TaskView.run("辅助工具 · 停用安装事务跟踪 / Disable Package Tracking", [
                    ("删除跟踪 hook 与脚本 / remove hooks & helper", disable_tracking),
                    ("校验已停用 / verify removal", verify_disabled),
                ])
                Status.set("✅ 已停用安装事务跟踪（历史账本保留）/ tracking disabled, ledger kept"
                           if ok else "❌ 停用安装事务跟踪失败 / failed")
                return ok

            if not os.path.isfile(PKGTRACK_SRC):
                Picker.message(title, ["找不到跟踪脚本 / helper missing:", PKGTRACK_SRC])
                return False

            def install_helper():
                ok, out = Shell.sudo(
                    f"install -Dm755 {shlex.quote(PKGTRACK_SRC)} {shlex.quote(PKGTRACK_BIN)}")
                if not ok:
                    return False, Shell.brief(out) or "install helper failed"
                ok, out = Shell.sudo(
                    f"install -d -m 755 {shlex.quote(PKGTRACK_LEDGER_DIR)}")
                if not ok:
                    return False, Shell.brief(out)
                return True

            def install_hooks():
                ok, out = Shell.sudo("mkdir -p /etc/pacman.d/hooks")
                if not ok:
                    return False, Shell.brief(out)
                for path, content in (
                    (PKGTRACK_PRE_HOOK, PKGTRACK_PRE_HOOK_CONTENT),
                    (PKGTRACK_POST_HOOK, PKGTRACK_POST_HOOK_CONTENT),
                ):
                    Shell.sudo_write(path, content)
                    ok, out = Shell.sudo(f"chmod 644 {shlex.quote(path)}")
                    if not ok:
                        return False, Shell.brief(out)
                return True

            def verify_tracking():
                if not _pkgtrack_enabled():
                    return False, "hook 或脚本未安装 / hooks or helper missing"
                ok, text = Shell.sudo_capture(f"cat {shlex.quote(PKGTRACK_PRE_HOOK)}")
                if not ok or "archinit-pkgtrack pre" not in text:
                    return False, "pre hook 校验失败 / pre hook invalid"
                ok, text = Shell.sudo_capture(f"cat {shlex.quote(PKGTRACK_POST_HOOK)}")
                if not ok or "archinit-pkgtrack post" not in text:
                    return False, "post hook 校验失败 / post hook invalid"
                return True

            ok = TaskView.run("辅助工具 · 启用安装事务跟踪 / Enable Package Tracking", [
                ("安装跟踪脚本与账本目录 / install helper & ledger dir", install_helper),
                ("写入 pacman pre/post hook / write hooks", install_hooks),
                ("校验 / verify", verify_tracking),
            ])
            Status.set("✅ 已启用安装事务跟踪，之后的 pacman/yay 事务会记入账本 / tracking enabled"
                       if ok else "❌ 启用安装事务跟踪失败 / failed")
            return ok

        if not txns:
            Picker.message(title, ["没有找到包含新安装包的事务记录。"])
            return CANCELLED

        rows = []
        for t in txns:
            when = str(t.get("time", "")).replace("T", " ")[:19]
            installed = t.get("installed") or []
            command = " ".join(str(t.get("command") or "").split())
            if len(command) > 80:
                command = command[:79] + "…"
            rows.append((f"#{t.get('id')}  {when}  {len(installed)} 个包", command or "-"))

        picked = Picker.choose(
            title, rows, initial=0, multi=True,
            subtitle="按时间倒序（最新在前）· 空格勾选 · 输入过滤（如 kde / plasma）· Enter 预览 · Esc 取消",
            notice="⚠️ 仅列出包含新安装包的事务；卸载使用 pacman -Rns（含不再需要的依赖）",
        )
        if not isinstance(picked, list):
            return CANCELLED
        ids = [str(txns[i]["id"]) for i in picked if 0 <= i < len(txns)]
        if not ids:
            return CANCELLED

        preview, err = _pacman_txn_json(["remove", *ids, "--dry-run", "--json"])
        if err or not isinstance(preview, dict):
            Picker.message(title, ["预览失败 / preview failed:", err or "未知错误"])
            return False
        present = preview.get("present") or []
        absent = preview.get("absent") or []
        removable = preview.get("removable") or []
        blocked = preview.get("blocked") or {}
        targets = preview.get("targets") or []
        if not preview.get("ok"):
            error = str(preview.get("error") or "未知错误")
            lines = ["无法统一卸载 / cannot remove:"]
            detail = error.splitlines()
            lines.extend(detail[:12])
            if len(detail) > 12:
                lines.append("… 输出过长，可用 tools/pacman-txn.py 查看完整信息")
            Picker.message(title, lines)
            return False
        if not present:
            Picker.message(title, ["这些事务里没有当前仍安装的包。"])
            return CANCELLED
        if not removable:
            lines = ["没有可安全卸载的包：以下包被其他已安装软件依赖"]
            for pkg in sorted(blocked)[:12]:
                deps = blocked[pkg] or []
                lines.append(f"{pkg} ← {' '.join(deps[:5])}")
            if len(blocked) > 12:
                lines.append(f"… 共 {len(blocked)} 个保留包")
            Picker.message(title, lines)
            return CANCELLED

        summary = f"将卸载 {len(removable)} 个新装包（含依赖共 {len(targets)} 个目标）"
        if blocked:
            summary += f" · 保留 {len(blocked)} 个被依赖包"
        if absent:
            summary += f" · 已不存在 {len(absent)} 个"
        while True:
            action = Picker.choose(
                "确认卸载 / Confirm Removal", [
                    ("确认卸载 / Remove", summary),
                    ("查看包列表 / Show packages", "查看本次事务中新安装的包"),
                    ("取消 / Cancel", ""),
                ],
                initial=2, show_filter=False, subtitle=summary,
                notice="⚠️ 卸载会删除软件包及不再需要的依赖，用户配置不会自动删除",
            )
            if action == 0:
                break
            if action == 1:
                detail_rows = [(p, "") for p in removable]
                detail_rows += [(p, "保留：被其他软件依赖") for p in sorted(blocked)]
                Picker.choose(
                    "将卸载的新装包 / Packages", detail_rows,
                    initial=0, show_filter=True,
                    subtitle=(f"卸载 {len(removable)} 个 · 保留 {len(blocked)} 个 · "
                              f"含依赖共 {len(targets)} 个目标"),
                )
                continue
            return CANCELLED

        pkgs = sorted(set(removable))

        def remove_packages():
            cmd = "pacman -Rns --noconfirm -- " + " ".join(shlex.quote(p) for p in pkgs)
            ok, out = Shell.sudo(cmd)
            if not ok:
                return False, Shell.brief(out) or "pacman -Rns failed"
            return True

        def verify_removed():
            rc, out = Shell.capture_all("pacman -Qq")
            if rc != 0:
                return False, "pacman -Qq 失败 / failed"
            installed = {line.strip() for line in out.splitlines() if line.strip()}
            remaining = [p for p in pkgs if p in installed]
            if remaining:
                return False, f"仍存在 / still installed: {' '.join(remaining[:5])}"
            return True

        ok = TaskView.run("辅助工具 · 软件包事务跟踪与卸载 / Package Transactions", [
            (f"卸载 {len(pkgs)} 个包（pacman -Rns）/ remove packages", remove_packages),
            ("校验已卸载 / verify removal", verify_removed),
        ])
        if ok:
            note = f"已卸载 {len(pkgs)} 个包（含依赖共 {len(targets)} 个目标）"
            if blocked:
                note += f"，保留被其他软件依赖的 {len(blocked)} 个"
            if absent:
                note += f"，跳过已不存在 {len(absent)} 个"
            Status.set(f"✅ {note} / removed")
        else:
            Status.set("❌ 按事务卸载失败 / uninstall failed")
        return ok

    # ── 隐藏依赖包启动项 ──
    @classmethod
    def hide_dependency_launchers(cls):
        hidden_now = _hidden_override_paths()
        state = (f"已隐藏 {len(hidden_now)} 项 / {len(hidden_now)} hidden" if hidden_now
                 else "未启用 / disabled")
        rows = [
            ("启用隐藏 / Enable", "先列出候选清单勾选要隐藏的依赖包启动项"),
            ("停用（恢复原样）/ Disable", "删除 ArchInit 创建的隐藏覆盖文件"),
        ]
        idx = Picker.choose(
            "隐藏依赖包启动项 / Hide Dependency Launcher Entries", rows,
            initial=0, subtitle=f"当前状态 / Current: {state}", show_filter=False,
            notice="⚠️ 仅隐藏 pacman 依赖包提供的启动项；不改系统文件，可随时停用恢复 / "
                   "hides only launchers from pacman dependency packages; system files untouched")
        if not isinstance(idx, int):
            return CANCELLED

        info = {"count": 0}
        if idx == 0:
            candidates, err = _launcher_candidates()
            if err:
                Picker.message("隐藏依赖包启动项 / Hide Dependency Launcher Entries", [err])
                return False
            if not candidates:
                Status.set("ℹ️ 没有可隐藏的依赖包启动项 / nothing to hide")
                return True
            crows = [
                (name, f"{pkg} · {os.path.relpath(src, SYSTEM_APP_DIR)}")
                for src, _target, pkg, name in candidates
            ]
            picked = Picker.choose(
                "选择要隐藏的启动项 / Choose Launchers to Hide", crows,
                initial=0, multi=True, preselected=set(range(len(crows))),
                subtitle="空格勾选/取消 · Enter 确认 · Esc 取消（默认全选）/ "
                         "Space toggles, Enter confirms, Esc cancels (all checked by default)")
            if not isinstance(picked, list):
                return CANCELLED
            selected = [candidates[i] for i in picked if 0 <= i < len(candidates)]

            def enable_hide():
                _remove_hidden_overrides()
                hidden = 0
                for src, target, _pkg, _name in selected:
                    try:
                        with open(src, encoding="utf-8", errors="replace") as f:
                            original = f.read()
                    except OSError as e:
                        return False, f"读取失败 / read failed: {src}: {e}"
                    os.makedirs(os.path.dirname(target), exist_ok=True)
                    Shell.write_file(target, _hidden_override_content(original))
                    hidden += 1
                _refresh_desktop_db()
                info["count"] = hidden
                return True

            def verify():
                got = _hidden_override_paths()
                if len(got) != info["count"]:
                    return False, (f"数量不一致 / count mismatch: "
                                   f"{len(got)} != {info['count']}")
                for path in got:
                    if "NoDisplay=true" not in Shell.read_file(path):
                        return False, f"缺少 NoDisplay=true: {path}"
                return True

            ok = TaskView.run("辅助工具 · 隐藏依赖包启动项 / Hide Dependency Launchers", [
                ("隐藏所选项 / hide selected launchers", enable_hide),
                ("刷新并校验 / refresh & verify", verify),
            ])
            if ok and info["count"]:
                Status.set(f"✅ 已隐藏 {info['count']} 个启动项，重启启动器或重新登录后生效 / "
                           f"hidden {info['count']} entries")
            elif ok:
                Status.set("✅ 没有隐藏任何启动项 / nothing hidden")
            else:
                Status.set("❌ 隐藏依赖包启动项失败 / failed")
            return ok

        def remove_hidden():
            info["count"] = _remove_hidden_overrides()
            return True

        def verify_removed():
            if _hidden_override_paths():
                return False, "仍存在隐藏覆盖文件 / hidden overrides remain"
            return True

        ok = TaskView.run("辅助工具 · 隐藏依赖包启动项 / Hide Dependency Launchers", [
            ("移除 ArchInit 创建的隐藏覆盖 / remove hidden overrides", remove_hidden),
            ("校验恢复原样 / verify removal", verify_removed),
        ])
        Status.set(f"✅ 已恢复 {info['count']} 个启动项（重启启动器或重新登录后生效）/ "
                   f"restored {info['count']} entries" if ok
                   else "❌ 恢复启动项失败 / failed")
        return ok

    # ── 更新 ArchInit ──
    @classmethod
    def update_archinit(cls):
        """在仓库目录里 `git pull` 更新脚本本体（不用删目录重新克隆）。

        `--ff-only`：只接受快进合并，历史冲突时宁可失败也不乱合；
        `--autostash`：本地有未提交改动时先暂存、拉完再弹回去。
        拉完提示重开脚本（当前进程用的是旧代码）。
        """
        repo = shlex.quote(ROOT_DIR)

        def check_repo():
            if not Shell.which("git"):
                return False, "未安装 git / git not found"
            if not os.path.isdir(os.path.join(ROOT_DIR, ".git")):
                return False, f"{ROOT_DIR} 不是 git 仓库 / not a git checkout"
            return True

        def pull():
            ok, out = Shell.quiet(f"git -C {repo} pull --ff-only --autostash")
            if not ok:
                return False, Shell.brief(out)
            _, head = Shell.capture_all(
                f"git -C {repo} log -1 --pretty=%h\\ %s")
            return True, head

        ok = TaskView.run("更新 ArchInit / Update ArchInit", [
            ("检查 git 仓库 / check repo", check_repo),
            ("git pull --ff-only --autostash", pull),
        ])
        Status.set("✅ ArchInit 已更新，重开脚本生效 / updated — restart the script" if ok
                   else "❌ 更新失败（本地修改冲突或无网络）/ update failed")
        return ok
