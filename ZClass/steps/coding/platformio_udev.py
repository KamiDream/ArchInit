"""编程初始化步骤。"""
import os
import shlex

from ...config import HOME, USER
from ...model import CANCELLED
from ...picker import Picker
from ...shell import Shell
from ...status import Status
from ...taskview import TaskView


from .common import _pick_toggle


PLATFORMIO_UDEV_URL = (
    "https://raw.githubusercontent.com/platformio/platformio-core/develop/"
    "platformio/assets/system/99-platformio-udev.rules"
)
PLATFORMIO_UDEV_PATH = "/etc/udev/rules.d/99-platformio-udev.rules"


def run():
    """开启/关闭 PlatformIO udev 规则（含 Raspberry Pi Pico、CH340/CP210x 等串口设备）。"""
    def installed():
        return Shell.ok(f"test -e {shlex.quote(PLATFORMIO_UDEV_PATH)}")

    def reload_udev():
        ok, out = Shell.sudo("udevadm control --reload-rules")
        if not ok:
            return False, Shell.brief(out)
        ok, out = Shell.sudo("udevadm trigger")
        if not ok:
            return False, Shell.brief(out)
        return True

    idx = _pick_toggle(
        "PlatformIO udev 规则（含 Pico）/ PlatformIO udev Rules (incl. Pico)", installed(),
        "启用规则 / Enable", "停用并删除规则 / Disable")
    if idx is None:
        return CANCELLED

    if idx == 0:
        def install_rules():
            if not Shell.which("curl"):
                return False, "未找到 curl / curl not found"
            rc, content = Shell.capture_all(f"curl -fsSL {PLATFORMIO_UDEV_URL}")
            if rc != 0 or 'idVendor}=="2e8a"' not in content:
                return False, Shell.brief(content) or "下载 udev 规则失败 / download failed"
            Shell.sudo_write(PLATFORMIO_UDEV_PATH, content.rstrip("\n") + "\n")
            ok, cur = Shell.sudo_capture(f"cat {PLATFORMIO_UDEV_PATH}")
            if not ok or 'idVendor}=="2e8a"' not in cur:
                return False, "规则写入校验失败 / rules not written"
            return True

        ok = TaskView.run("编程初始化 · PlatformIO udev 规则 / PlatformIO udev Rules", [
            ("下载并写入 /etc/udev/rules.d/99-platformio-udev.rules", install_rules),
            ("重载 udev 规则 / reload udev rules", reload_udev),
        ])
        if ok:
            Status.set("✅ PlatformIO udev 规则已启用，重新插拔开发板后生效 / enabled — replug the board")
        else:
            Status.set("❌ 启用 PlatformIO udev 规则失败 / failed")
        return ok

    def remove_rules():
        if not Shell.which("udevadm"):
            return False, "未找到 udevadm / udevadm not found"
        if installed():
            ok, out = Shell.sudo(f"rm -f {shlex.quote(PLATFORMIO_UDEV_PATH)}")
            if not ok:
                return False, Shell.brief(out)
        if installed():
            return False, "规则文件未删除 / rules not removed"
        return True

    ok = TaskView.run("编程初始化 · PlatformIO udev 规则 / PlatformIO udev Rules", [
        ("删除 /etc/udev/rules.d/99-platformio-udev.rules", remove_rules),
        ("重载 udev 规则 / reload udev rules", reload_udev),
    ])
    if ok:
        Status.set("✅ PlatformIO udev 规则已停用并删除，重新插拔开发板后生效 / disabled — replug the board")
    else:
        Status.set("❌ 停用 PlatformIO udev 规则失败 / failed")
    return ok
