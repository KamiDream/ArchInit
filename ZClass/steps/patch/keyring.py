"""辅助工具：重建 pacman 密钥环。"""
from ...shell import Shell
from ...status import Status
from ...taskview import TaskView


def run():
    def check_tool():
        if not Shell.which("pacman-key"):
            return False, "未找到 pacman-key / pacman-key not found"
        return True

    def init_keyring():
        ok, out = Shell.sudo("pacman-key --init")
        return ok, Shell.brief(out)

    def populate():
        ok, out = Shell.sudo("pacman-key --populate archlinux")
        if not ok:
            return False, Shell.brief(out)
        if Shell.ok("test -f /usr/share/pacman/keyrings/archlinuxcn.gpg"):
            ok, out = Shell.sudo("pacman-key --populate archlinuxcn")
            if not ok:
                return False, Shell.brief(out)
        return True

    def update_keyring_pkg():
        ok, out = Shell.sudo("pacman -Sy --needed --noconfirm archlinux-keyring")
        return ok, Shell.brief(out)

    def verify():
        ok, _ = Shell.sudo("pacman-key --list-keys >/dev/null 2>&1")
        if not ok:
            return False, "密钥环校验失败 / keyring verification failed"
        return True

    ok = TaskView.run("辅助工具 · 重建密钥环 / Rebuild Keyring", [
        ("检查 pacman-key / check tool", check_tool),
        ("初始化密钥环 / pacman-key --init", init_keyring),
        ("导入 Arch Linux 密钥 / pacman-key --populate archlinux", populate),
        ("更新 archlinux-keyring / update keyring package", update_keyring_pkg),
        ("校验密钥环 / verify keyring", verify),
    ])
    Status.set("✅ 密钥环已重建 / keyring rebuilt" if ok
               else "❌ 重建密钥环失败 / rebuild keyring failed")
    return ok
