"""辅助工具步骤。"""
import json
import os
import re
import shlex
import sys

from ...config import HOME, ROOT_DIR, USER
from ...model import CANCELLED
from ...picker import Picker
from ...shell import Shell
from ...status import Status
from ...taskview import TaskView


PACMAN_TXN_SCRIPT = os.path.join(ROOT_DIR, "ZClass/steps/patch/pacman_txn.py")
PKGTRACK_SRC = os.path.join(ROOT_DIR, "ZClass/steps/patch/archinit_pkgtrack.py")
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

def _pkgtrack_enabled():
    return (os.path.isfile(PKGTRACK_BIN) and os.access(PKGTRACK_BIN, os.X_OK)
            and os.path.isfile(PKGTRACK_PRE_HOOK)
            and os.path.isfile(PKGTRACK_POST_HOOK))

def _pacman_txn_json(args):
    """调用 pacman_txn.py 的 JSON 接口，返回 (data, error)。"""
    if not os.path.isfile(PACMAN_TXN_SCRIPT):
        return None, f"找不到工具脚本 / helper not found: {PACMAN_TXN_SCRIPT}"
    python = sys.executable or "python3"
    cmd = " ".join(shlex.quote(str(x)) for x in (python, PACMAN_TXN_SCRIPT, *args))
    rc, out = Shell.capture_all(cmd)
    try:
        return json.loads(out), ""
    except (TypeError, ValueError):
        return None, out.strip() or f"工具执行失败 / helper failed (rc={rc})"


def run():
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
            lines.append("… 输出过长，可用 ZClass/steps/patch/pacman_txn.py 查看完整信息")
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
