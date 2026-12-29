#!/usr/bin/python3
"""ArchInit package transaction tracker (pacman hook helper).

PreTransaction: snapshot installed packages and explicit set.
PostTransaction: diff snapshots and append one JSON line to the ledger.

The tracker never fails the pacman transaction; errors go to
/var/log/archinit-pkgtrack.log.
"""

import json
import os
import re
import subprocess
import sys
from datetime import datetime

STATE = os.environ.get(
    "ARCHINIT_PKGTRACK_STATE", "/run/archinit-pkgtrack/pre.json")
LEDGER = os.environ.get(
    "ARCHINIT_PKGTRACK_LEDGER", "/var/lib/archinit-pkgtrack/transactions.jsonl")
PACMAN_LOG = os.environ.get(
    "ARCHINIT_PKGTRACK_PACMAN_LOG", "/var/log/pacman.log")
ERROR_LOG = "/var/log/archinit-pkgtrack.log"

TS_STARTED = re.compile(r"^\[([^\]]+)\] \[ALPM\] transaction started$")


def now_ts():
    return datetime.now().astimezone().strftime("%Y-%m-%dT%H:%M:%S%z")


def query_packages():
    r = subprocess.run(["pacman", "-Q"], capture_output=True, text=True,
                       check=False)
    pkgs = {}
    if r.returncode == 0:
        for line in r.stdout.splitlines():
            parts = line.split()
            if len(parts) >= 2:
                pkgs[parts[0]] = parts[1]
    return pkgs


def query_explicit():
    r = subprocess.run(["pacman", "-Qeq"], capture_output=True, text=True,
                       check=False)
    if r.returncode != 0:
        return set()
    return set(r.stdout.splitlines())


def command_line():
    """向上查找 pacman 进程命令行（hook 父进程可能是 sh 或 pacman）。"""
    try:
        pid = os.getppid()
    except OSError:
        return ""
    for _ in range(6):
        try:
            with open(f"/proc/{pid}/cmdline", "rb") as f:
                raw = f.read()
            cmd = raw.replace(b"\0", b" ").decode("utf-8", "replace").strip()
            if cmd and os.path.basename(cmd.split()[0]) == "pacman":
                return cmd
            with open(f"/proc/{pid}/status", encoding="utf-8",
                      errors="replace") as f:
                ppid = None
                for line in f:
                    if line.startswith("PPid:"):
                        ppid = int(line.split()[1])
                        break
            if not ppid or ppid <= 1:
                break
            pid = ppid
        except (OSError, ValueError):
            break
    return ""


def last_transaction_start():
    """从 pacman.log 尾部取当前事务的 started 时间戳，便于和日志合并。"""
    try:
        with open(PACMAN_LOG, "rb") as f:
            f.seek(0, os.SEEK_END)
            size = f.tell()
            f.seek(max(0, size - 65536))
            data = f.read().decode("utf-8", "replace")
        for line in reversed(data.splitlines()):
            m = TS_STARTED.match(line.strip())
            if m:
                return m.group(1)
    except OSError:
        pass
    return ""


def pre():
    state = {
        "time": now_ts(),
        "command": command_line(),
        "packages": query_packages(),
        "explicit": sorted(query_explicit()),
    }
    os.makedirs(os.path.dirname(STATE) or "/run", exist_ok=True)
    tmp = STATE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False)
    os.replace(tmp, STATE)


def post():
    try:
        with open(STATE, encoding="utf-8") as f:
            before = json.load(f)
    except (OSError, ValueError):
        return

    after_pkgs = query_packages()
    after_explicit = query_explicit()
    before_pkgs = before.get("packages") or {}

    installed = sorted(p for p in after_pkgs if p not in before_pkgs)
    removed = sorted(p for p in before_pkgs if p not in after_pkgs)
    upgraded = sorted(
        p for p in after_pkgs
        if p in before_pkgs and after_pkgs[p] != before_pkgs[p]
    )
    explicit = sorted(p for p in installed if p in after_explicit)

    if installed or removed or upgraded:
        entry = {
            "time": last_transaction_start() or before.get("time") or now_ts(),
            "finished": now_ts(),
            "command": before.get("command") or "",
            "installed": installed,
            "upgraded": upgraded,
            "removed": removed,
            "explicit": explicit,
        }
        os.makedirs(os.path.dirname(LEDGER) or "/var/lib", exist_ok=True)
        with open(LEDGER, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")

    try:
        os.remove(STATE)
    except OSError:
        pass


def log_error(msg):
    try:
        with open(ERROR_LOG, "a", encoding="utf-8") as f:
            f.write(f"{now_ts()} {msg}\n")
    except OSError:
        pass


def main():
    action = sys.argv[1] if len(sys.argv) > 1 else ""
    try:
        if action == "pre":
            pre()
        elif action == "post":
            post()
    except Exception as exc:  # noqa: BLE001
        log_error(f"{action}: {exc}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
