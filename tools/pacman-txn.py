#!/usr/bin/env python3
"""按 pacman 事务查看安装记录并统一卸载。

pacman.log 会记录每次事务里新安装、升级、移除的包。
本工具把一次 `pacman -S ...` / `yay -S ...` 调用对应的事务识别出来，
选择一个或多个事务后，把其中新安装且当前仍存在的包一起交给
`pacman -Rns` 卸载（同时清理不再被需要的依赖）。

示例：
    ./pacman-txn.py list
    ./pacman-txn.py list --all --match kde
    ./pacman-txn.py show 12
    ./pacman-txn.py remove 12
    ./pacman-txn.py remove 12 13 --dry-run
"""

import argparse
import json
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass, field

DEFAULT_LOG = "/var/log/pacman.log"

LINE_RE = re.compile(r"^\[(?P<ts>[^\]]+)\]\s+\[(?P<kind>[A-Z0-9-]+)\]\s*(?P<msg>.*)$")
RUNNING_RE = re.compile(r"^Running '(.*)'$")
EVENT_RE = re.compile(r"^(installed|reinstalled|upgraded|downgraded|removed)\s+(\S+)")

# 这些包如果出现在一次“统一卸载”中，说明很可能误选了系统基础事务。
CRITICAL_PACKAGES = {
    "base", "base-devel", "filesystem", "glibc", "linux", "linux-firmware",
    "linux-lts", "linux-zen", "systemd", "pacman", "bash", "coreutils",
    "util-linux", "sudo", "shadow", "binutils", "gcc", "gcc-libs",
    "mkinitcpio", "grub", "efibootmgr", "systemd-boot", "btrfs-progs",
    "openssh", "networkmanager", "ly",
}


@dataclass
class Transaction:
    id: int = 0
    started: str = ""
    command: str = ""
    installed: list[str] = field(default_factory=list)
    upgraded: list[str] = field(default_factory=list)
    removed: list[str] = field(default_factory=list)

    def as_dict(self):
        return {
            "id": self.id,
            "time": self.started,
            "command": self.command,
            "installed": self.installed,
            "upgraded": self.upgraded,
            "removed": self.removed,
        }


def parse_log(path):
    """解析 pacman.log，返回有 installed 事务的列表（按时间顺序编号）。"""
    transactions = []
    current = None
    last_command = ""

    def finish():
        nonlocal current
        if current is not None:
            transactions.append(current)
            current = None

    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            for raw in f:
                line = raw.rstrip("\n")
                m = LINE_RE.match(line)
                if not m:
                    continue
                ts, kind, msg = m.group("ts"), m.group("kind"), m.group("msg").strip()

                if kind == "PACMAN":
                    run = RUNNING_RE.match(msg)
                    if run:
                        last_command = run.group(1)
                    continue

                if kind != "ALPM":
                    continue

                if msg == "transaction started":
                    finish()
                    current = Transaction(started=ts, command=last_command)
                    continue

                if msg == "transaction completed":
                    finish()
                    continue

                em = EVENT_RE.match(msg)
                if not em:
                    continue
                action, pkg = em.group(1), em.group(2)
                if current is None:
                    current = Transaction(started=ts, command=last_command)
                if action == "installed":
                    current.installed.append(pkg)
                elif action in ("upgraded", "downgraded"):
                    current.upgraded.append(pkg)
                elif action == "removed":
                    current.removed.append(pkg)
    except FileNotFoundError:
        return []

    finish()
    install_txns = [t for t in transactions if t.installed]
    for idx, txn in enumerate(install_txns, 1):
        txn.id = idx
    return install_txns


def pretty_time(ts):
    return ts.replace("T", " ")


def short_command(cmd, limit=90):
    cmd = " ".join((cmd or "").split())
    if not cmd:
        return "-"
    return cmd if len(cmd) <= limit else cmd[:limit - 1] + "…"


def find_transactions(txns, ids):
    by_id = {t.id: t for t in txns}
    selected = []
    missing = []
    for raw in ids:
        try:
            idx = int(raw)
        except ValueError:
            missing.append(raw)
            continue
        txn = by_id.get(idx)
        if txn is None:
            missing.append(str(idx))
        else:
            selected.append(txn)
    return selected, missing


def cmd_list(args, txns):
    items = txns
    if args.match:
        needle = args.match.lower()
        items = [
            t for t in items
            if needle in (t.command or "").lower()
            or any(needle in p.lower() for p in t.installed)
        ]
    if args.id_min is not None:
        items = [t for t in items if t.id >= args.id_min]
    if args.id_max is not None:
        items = [t for t in items if t.id <= args.id_max]
    # 日志按时间追加，倒序后就是最新的在最前面。
    items = list(reversed(items))
    matched_count = len(items)
    if not args.all:
        items = items[:args.limit]

    if args.json:
        print(json.dumps([t.as_dict() for t in items], ensure_ascii=False, indent=2))
        return 0

    if not items:
        print("没有匹配的安装事务。")
        return 0

    print(f"{'ID':>4}  {'时间':<24}  {'新装':>4}  {'命令'}")
    print("-" * 90)
    for t in items:
        print(f"{t.id:>4}  {pretty_time(t.started):<24}  "
              f"{len(t.installed):>4}  {short_command(t.command)}")
    if not args.all and matched_count > len(items):
        print(f"\n仅显示最近 {len(items)} 条（匹配 {matched_count} 条，共 {len(txns)} 条），"
              "使用 --all 或 --match 查看更多。")
    return 0


def cmd_show(args, txns):
    selected, missing = find_transactions(txns, args.ids)
    if missing:
        print(f"找不到事务 ID：{', '.join(missing)}", file=sys.stderr)
        return 1
    for t in selected:
        print(f"事务 #{t.id}  {pretty_time(t.started)}")
        print(f"命令: {t.command or '-'}")
        print(f"新安装 ({len(t.installed)}):")
        for p in t.installed:
            print(f"  {p}")
        if t.upgraded:
            print(f"升级 ({len(t.upgraded)}): {' '.join(t.upgraded)}")
        if t.removed:
            print(f"移除 ({len(t.removed)}): {' '.join(t.removed)}")
        print()
    return 0


def installed_packages():
    r = subprocess.run(["pacman", "-Qq"], capture_output=True, text=True, check=False)
    if r.returncode != 0:
        return None
    return set(r.stdout.splitlines())


def preview_removal(pkgs):
    """用 pacman -Rs --print 预演 -Rns 会删掉哪些包（不实际执行）。"""
    r = subprocess.run(
        ["pacman", "-Rs", "--print", "--noconfirm", "--", *pkgs],
        capture_output=True, text=True, check=False,
    )
    targets = [line.strip() for line in r.stdout.splitlines() if line.strip()]
    return r.returncode == 0, targets, (r.stdout + r.stderr).strip()


def cmd_remove_json(args, txns):
    """--dry-run --json：给 ArchInit TUI 用的机器可读预览。"""
    result = {
        "ok": False,
        "selected": [],
        "present": [],
        "absent": [],
        "targets": [],
        "critical": [],
        "error": "",
    }
    selected, missing = find_transactions(txns, args.ids)
    if missing:
        result["error"] = "找不到事务 ID：" + ", ".join(missing)
        print(json.dumps(result, ensure_ascii=False))
        return 1

    result["selected"] = [t.id for t in selected]
    pkgs = []
    seen = set()
    for t in selected:
        for p in t.installed:
            if p not in seen:
                seen.add(p)
                pkgs.append(p)

    current = installed_packages()
    if current is None:
        result["error"] = "无法执行 pacman -Qq"
        print(json.dumps(result, ensure_ascii=False))
        return 1
    present = [p for p in pkgs if p in current]
    absent = [p for p in pkgs if p not in current]
    result["present"] = present
    result["absent"] = absent
    if not present:
        result["ok"] = True
        print(json.dumps(result, ensure_ascii=False))
        return 0

    critical = sorted(set(present) & CRITICAL_PACKAGES)
    result["critical"] = critical
    if critical and not args.allow_critical:
        result["error"] = "选中内容包含系统关键包：" + " ".join(critical)
        print(json.dumps(result, ensure_ascii=False))
        return 1

    ok, targets, detail = preview_removal(present)
    result["targets"] = targets
    if not ok:
        result["error"] = detail or "依赖检查失败"
        print(json.dumps(result, ensure_ascii=False))
        return 1

    result["ok"] = True
    print(json.dumps(result, ensure_ascii=False))
    return 0


def cmd_remove(args, txns):
    if args.json and args.dry_run:
        return cmd_remove_json(args, txns)

    selected, missing = find_transactions(txns, args.ids)
    if missing:
        print(f"找不到事务 ID：{', '.join(missing)}", file=sys.stderr)
        return 1

    pkgs = []
    seen = set()
    for t in selected:
        for p in t.installed:
            if p not in seen:
                seen.add(p)
                pkgs.append(p)

    current = installed_packages()
    if current is None:
        print("无法执行 pacman -Qq（请确认是 Arch 系统且 pacman 可用）。", file=sys.stderr)
        return 1
    present = [p for p in pkgs if p in current]
    absent = [p for p in pkgs if p not in current]

    for t in selected:
        print(f"选中事务 #{t.id}  {pretty_time(t.started)}  {short_command(t.command)}")
    if absent:
        print(f"\n已不存在的包（跳过 {len(absent)} 个）：{' '.join(absent)}")
    if not present:
        print("\n这些事务里没有当前仍安装的包。")
        return 0

    critical = sorted(set(present) & CRITICAL_PACKAGES)
    if critical and not args.allow_critical:
        print("\n⚠️ 选中内容包含系统关键包，已拒绝卸载：", file=sys.stderr)
        print("   " + " ".join(critical), file=sys.stderr)
        print("   这很可能是初始系统安装事务。若确定要操作，请显式加 --allow-critical。",
              file=sys.stderr)
        return 1

    ok, targets, detail = preview_removal(present)
    if not ok:
        print("\n⚠️ 无法统一卸载，存在其他包依赖其中一些包：", file=sys.stderr)
        lines = detail.splitlines()
        for line in lines[:20]:
            print(line, file=sys.stderr)
        if len(lines) > 20:
            print(f"...（省略 {len(lines) - 20} 行）", file=sys.stderr)
        print("\n请先用 `pacman -Qi <包>` 查看 Required By，或 `pactree -r <包>` 查看反向依赖。",
              file=sys.stderr)
        return 1

    print(f"\n将卸载这些事务中新安装且仍存在的包（{len(present)} 个）：")
    print("  " + " ".join(present))
    print(f"\npacman -Rns 将处理的目标（含不再需要的依赖，共 {len(targets)} 个）：")
    for t in targets:
        print(f"  {t}")

    if args.dry_run:
        print("\n--dry-run：未执行卸载。")
        return 0

    if not args.yes:
        if not sys.stdin.isatty():
            print("\n非交互环境请显式加 --yes。", file=sys.stderr)
            return 1
        answer = input("\n确认执行 `sudo pacman -Rns`? [y/N] ").strip().lower()
        if answer not in ("y", "yes"):
            print("已取消。")
            return 0

    if not shutil.which("sudo") and not args.no_sudo:
        print("找不到 sudo。", file=sys.stderr)
        return 1
    cmd = ["pacman", "-Rns", "--noconfirm", "--", *present]
    if not args.no_sudo:
        cmd = ["sudo", *cmd]
    print("\n执行：" + " ".join(cmd))
    return subprocess.run(cmd, check=False).returncode


def main():
    parser = argparse.ArgumentParser(
        description="按 pacman.log 中的事务查看安装记录并统一卸载。",
    )
    parser.add_argument("--log", default=DEFAULT_LOG, help=f"pacman 日志路径（默认 {DEFAULT_LOG}）")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_list = sub.add_parser("list", help="按时间倒序列出包含新安装包的事务")
    p_list.add_argument("-n", "--limit", type=int, default=20, help="显示最近 N 条（默认 20，最新在前）")
    p_list.add_argument("--all", action="store_true", help="显示全部")
    p_list.add_argument("--match", help="按命令或包名过滤（不区分大小写）")
    p_list.add_argument("--id-min", type=int, help="只显示 ID >= 该值的事务")
    p_list.add_argument("--id-max", type=int, help="只显示 ID <= 该值的事务")
    p_list.add_argument("--json", action="store_true", help="输出 JSON")
    p_list.set_defaults(func=cmd_list)

    p_show = sub.add_parser("show", help="显示指定事务安装的包")
    p_show.add_argument("ids", nargs="+", help="事务 ID")
    p_show.set_defaults(func=cmd_show)

    p_remove = sub.add_parser("remove", help="卸载指定事务中新安装的包")
    p_remove.add_argument("ids", nargs="+", help="事务 ID")
    p_remove.add_argument("--dry-run", action="store_true", help="只预览，不执行")
    p_remove.add_argument("--json", action="store_true", help="配合 --dry-run 输出 JSON 预览")
    p_remove.add_argument("-y", "--yes", action="store_true", help="不再询问确认")
    p_remove.add_argument("--allow-critical", action="store_true",
                          help="允许卸载包含系统关键包的事务（危险）")
    p_remove.add_argument("--no-sudo", action="store_true", help="直接调用 pacman（当前已是 root）")
    p_remove.set_defaults(func=cmd_remove)

    args = parser.parse_args()
    txns = parse_log(args.log)
    return args.func(args, txns)


if __name__ == "__main__":
    sys.exit(main())
