"""辅助工具：清理残留的 pacman 数据库锁。"""
from ...shell import Shell
from ...status import Status
from ...taskview import TaskView

PACMAN_LOCK = "/var/lib/pacman/db.lck"


def run():
    state = {"existed": False}

    def check():
        if not Shell.ok(f"test -e {PACMAN_LOCK}"):
            return True
        state["existed"] = True
        if Shell.ok("pgrep -x pacman >/dev/null 2>&1 || "
                    "pgrep -x yay >/dev/null 2>&1 || "
                    "pgrep -x paru >/dev/null 2>&1"):
            return False, "检测到 pacman/yay/paru 正在运行 / package manager is running"
        if Shell.which("fuser") and Shell.ok(f"fuser {PACMAN_LOCK} >/dev/null 2>&1"):
            return False, "锁文件正被进程占用 / lock is held by a process"
        return True

    def remove_lock():
        if not state["existed"]:
            return True
        ok, out = Shell.sudo(f"rm -f {PACMAN_LOCK}")
        return ok, Shell.brief(out)

    def verify():
        if Shell.ok(f"test -e {PACMAN_LOCK}"):
            return False, "锁文件仍然存在 / lock still exists"
        return True

    ok = TaskView.run("辅助工具 · 清理 pacman 锁 / Clear Pacman Lock", [
        ("检查锁文件与进程 / check lock & processes", check),
        ("删除残留锁文件 / remove stale lock", remove_lock),
        ("校验 / verify", verify),
    ])
    if ok:
        if state["existed"]:
            Status.set("✅ 已清理残留的 pacman 锁 / stale pacman lock cleared")
        else:
            Status.set("ℹ️ 未发现 pacman 锁文件 / no pacman lock found")
    else:
        Status.set("❌ 清理 pacman 锁失败 / clear lock failed")
    return ok
