"""工具步骤：UU 加速器、Timeshift 升级前快照、更新 ArchInit。"""
import os
import shlex

from ..config import ROOT_DIR, USER
from ..model import CANCELLED
from ..picker import Picker
from ..shell import Shell
from ..status import Status
from ..taskview import TaskView

TIMESHIFT_CONFIG = "/etc/archinit/timeshift-upgrade.conf"
TIMESHIFT_HOOK = "/etc/pacman.d/hooks/00-timeshift-pre-upgrade.hook"
TIMESHIFT_SCRIPT = "/usr/local/bin/archinit-timeshift-pre-upgrade"
TIMESHIFT_DEFAULTS = {
    "ENABLED": "1",
    "DEDUP_WINDOW_MINUTES": "30",
    "SNAPSHOT_COMMENT": "ArchInit pre-upgrade",
    "SNAPSHOT_TAG": "O",
    "TIMESHIFT_BIN": "/usr/bin/timeshift",
    "TIMESHIFT_EXTRA_ARGS": "",
}
TIMESHIFT_SCRIPT_CONTENT = r"""#!/bin/sh
# Managed by ArchInit — create a Timeshift snapshot before pacman/yay upgrades.
set -u

CONFIG=/etc/archinit/timeshift-upgrade.conf
[ -r "$CONFIG" ] && . "$CONFIG"

ENABLED=${ENABLED:-1}
[ "$ENABLED" = "1" ] || exit 0

WINDOW_MINUTES=${DEDUP_WINDOW_MINUTES:-30}
COMMENT_PREFIX=${SNAPSHOT_COMMENT:-ArchInit pre-upgrade}
SNAPSHOT_TAG=${SNAPSHOT_TAG:-O}
TS_BIN=${TIMESHIFT_BIN:-/usr/bin/timeshift}
EXTRA_ARGS=${TIMESHIFT_EXTRA_ARGS:-}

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

comment="$COMMENT_PREFIX $(date '+%Y-%m-%d %H:%M:%S')"
# shellcheck disable=SC2086
if "$TS_BIN" --create --comments "$comment" --tags "$SNAPSHOT_TAG" --scripted $EXTRA_ARGS; then
    printf '%s\n' "$now" > "$LAST"
    echo "archinit-timeshift: snapshot created: $comment"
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
            ("修改参数 / Configure", "去重时间窗口 / 备注前缀 / 快照标签"),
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
                return True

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
        if ok:
            Status.set(
                f"✅ Timeshift 快照参数已保存（窗口 {cfg['DEDUP_WINDOW_MINUTES']} 分钟，"
                f"标签 {cfg['SNAPSHOT_TAG']}）/ saved")
        else:
            Status.set(f"❌ 保存参数失败 / failed: {msg}")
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
