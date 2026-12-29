"""救援模式：从 Live 环境离线更新目标系统的引导配置。"""
import shlex

from ...model import CANCELLED
from ...picker import Picker
from ...shell import Shell
from ...status import Status
from ...taskview import TaskView
from .common import confirm

TARGET = "/mnt"


def _sudo_test(flag, path):
    return Shell.ok(f"sudo -n test {flag} {shlex.quote(path)}")


def _mounted(path):
    out = Shell.capture(
        f"findmnt -n -o TARGET --target {shlex.quote(path)} 2>/dev/null").strip()
    return out == path


def _fstab_has_mount(target_dir):
    ok, text = Shell.sudo_capture(f"cat {shlex.quote(TARGET + '/etc/fstab')}")
    if not ok:
        return False
    for line in text.splitlines():
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        parts = s.split()
        if len(parts) >= 2 and parts[1] == target_dir:
            return True
    return False


def _check_target():
    if not Shell.which("arch-chroot"):
        return False, "未找到 arch-chroot（请从 Arch Live 环境运行）/ arch-chroot not found"
    if not (_sudo_test("-f", TARGET + "/etc/os-release")
            or _sudo_test("-f", TARGET + "/etc/arch-release")):
        return False, ("目标系统未挂载到 /mnt（缺少 /mnt/etc/os-release）/ "
                       "mount the target root at /mnt first")
    if _fstab_has_mount("/boot") and not _mounted(TARGET + "/boot"):
        return False, ("目标 /etc/fstab 使用独立 /boot，但 /mnt/boot 未挂载 / "
                       "mount the target /boot first")
    return True, ""


def _detect_target():
    if _sudo_test("-x", TARGET + "/usr/bin/grub-mkconfig") and (
            _sudo_test("-d", TARGET + "/boot/grub")
            or _sudo_test("-f", TARGET + "/boot/grub/grub.cfg")):
        return "grub"
    if _sudo_test("-x", TARGET + "/usr/bin/bootctl") and (
            _sudo_test("-d", TARGET + "/boot/loader")
            or _sudo_test("-d", TARGET + "/boot/EFI/systemd")
            or _sudo_test("-d", TARGET + "/boot/EFI/BOOT")):
        return "systemd-boot"
    return ""


def run():
    title = "救援模式 · 离线更新引导 / Offline Update Bootloader"
    ok, msg = _check_target()
    if not ok:
        Picker.message(title, [msg])
        return False

    kind = _detect_target()
    if not kind:
        Picker.message(title, [
            "未在 /mnt 检测到 GRUB 或 systemd-boot。",
            "请确认目标 /boot 已挂载，且目标系统已安装对应引导器。",
        ])
        return False

    if not confirm(
            f"确认离线更新引导（{kind}）/ Confirm Offline Update Bootloader",
            "目标 /mnt · 将在 arch-chroot 中更新引导配置，请确认挂载点无误"):
        return CANCELLED

    def update():
        if kind == "grub":
            cmd = "arch-chroot /mnt grub-mkconfig -o /boot/grub/grub.cfg"
        else:
            cmd = "arch-chroot /mnt bootctl update"
        ok, out = Shell.sudo(cmd)
        return ok, Shell.brief(out)

    def verify():
        if kind == "grub":
            if not _sudo_test("-s", TARGET + "/boot/grub/grub.cfg"):
                return False, "未生成 /mnt/boot/grub/grub.cfg"
            return True
        if not (_sudo_test("-f", TARGET + "/boot/EFI/systemd/systemd-bootx64.efi")
                or _sudo_test("-f", TARGET + "/boot/EFI/BOOT/BOOTX64.EFI")
                or _sudo_test("-d", TARGET + "/boot/loader")):
            return False, "未找到 /mnt/boot 下的 systemd-boot 文件 / systemd-boot files missing"
        return True

    ok = TaskView.run(f"{title}（{kind}）", [
        (f"在 arch-chroot /mnt 更新 {kind} 引导 / update bootloader", update),
        ("校验目标引导文件 / verify target boot files", verify),
    ])
    Status.set(f"✅ 离线更新 {kind} 引导完成 / offline bootloader updated" if ok
               else f"❌ 离线更新 {kind} 引导失败 / offline bootloader update failed")
    return ok
