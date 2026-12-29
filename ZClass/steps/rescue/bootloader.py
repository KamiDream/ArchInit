"""救援模式：更新 GRUB / systemd-boot 引导配置。"""
import shlex

from ...model import CANCELLED
from ...picker import Picker
from ...shell import Shell
from ...status import Status
from ...taskview import TaskView
from .common import confirm


def _sudo_test(flag, path):
    # /boot 可能只有 root 可读（vfat umask 0077），不能用 os.path 直接判断。
    return Shell.ok(f"sudo -n test {flag} {shlex.quote(path)}")


def _detect_bootloader():
    if Shell.which("grub-mkconfig") and (
            _sudo_test("-d", "/boot/grub")
            or _sudo_test("-f", "/boot/grub/grub.cfg")):
        return "grub"
    if Shell.which("bootctl") and (
            _sudo_test("-d", "/boot/loader")
            or _sudo_test("-d", "/boot/EFI/systemd")
            or _sudo_test("-d", "/boot/EFI/BOOT")):
        return "systemd-boot"
    return ""


def run():
    kind = _detect_bootloader()
    if not kind:
        Picker.message("救援模式 · 更新引导 / Update Bootloader", [
            "未检测到 GRUB 或 systemd-boot。",
            "请确认 /boot 已挂载，且已安装对应引导器。",
        ])
        return False

    if not confirm(
            f"确认更新引导（{kind}）/ Confirm Update Bootloader",
            "将重新生成当前系统的引导配置，请确认 /boot 已正确挂载"):
        return CANCELLED

    def update():
        if kind == "grub":
            ok, out = Shell.sudo("grub-mkconfig -o /boot/grub/grub.cfg")
        else:
            ok, out = Shell.sudo("bootctl update")
        return ok, Shell.brief(out)

    def verify():
        if kind == "grub":
            if not _sudo_test("-s", "/boot/grub/grub.cfg"):
                return False, "未生成 /boot/grub/grub.cfg"
            return True
        if not (_sudo_test("-f", "/boot/EFI/systemd/systemd-bootx64.efi")
                or _sudo_test("-f", "/boot/EFI/BOOT/BOOTX64.EFI")
                or _sudo_test("-d", "/boot/loader")):
            return False, "未找到 systemd-boot 文件 / systemd-boot files missing"
        return True

    ok = TaskView.run(f"救援模式 · 更新引导 / Update Bootloader（{kind}）", [
        (f"更新引导配置（{kind}）/ update bootloader", update),
        ("校验 / verify", verify),
    ])
    Status.set(f"✅ {kind} 引导已更新 / bootloader updated" if ok
               else f"❌ {kind} 引导更新失败 / bootloader update failed")
    return ok
