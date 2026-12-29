"""救援模式：重新生成 initramfs。"""
import os

from ...model import CANCELLED
from ...shell import Shell
from ...status import Status
from ...taskview import TaskView
from .common import confirm


def run():
    if not confirm(
            "确认重新生成 initramfs / Confirm Initramfs Regeneration",
            "将执行 mkinitcpio -P，重新生成 /boot 下的 initramfs 镜像"):
        return CANCELLED

    def check():
        if not Shell.which("mkinitcpio"):
            return False, "未找到 mkinitcpio / mkinitcpio not found"
        if not os.path.isfile("/etc/mkinitcpio.conf"):
            return False, "未找到 /etc/mkinitcpio.conf"
        return True

    def regenerate():
        ok, out = Shell.sudo("mkinitcpio -P")
        return ok, Shell.brief(out)

    def verify():
        ok, out = Shell.sudo_capture(
            "ls /boot/initramfs-*.img /boot/EFI/Linux/*.efi 2>/dev/null || true")
        if not ok or not out.strip():
            return False, "未在 /boot 找到 initramfs 或 UKI 镜像 / no initramfs/UKI image in /boot"
        return True

    ok = TaskView.run("救援模式 · 重新生成 initramfs / Regenerate Initramfs", [
        ("检查 mkinitcpio 配置 / check mkinitcpio", check),
        ("运行 mkinitcpio -P / regenerate initramfs", regenerate),
        ("校验镜像 / verify images", verify),
    ])
    Status.set("✅ initramfs 已重新生成 / initramfs regenerated" if ok
               else "❌ 重新生成 initramfs 失败 / regenerate initramfs failed")
    return ok
