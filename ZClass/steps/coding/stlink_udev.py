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


STLINK_RULES = "/etc/udev/rules.d/99-stlink.rules"

STLINK_RULES_CONTENT = r"""# ST-LINK/V1, V2, V2-1 and V3 debug probes.
# Group "uucp" for Arch Linux; uaccess ACL for the active local session.
SUBSYSTEMS=="usb", ATTRS{idVendor}=="0483", ATTRS{idProduct}=="3744", \
    MODE="660", GROUP="uucp", TAG+="uaccess", ENV{ID_MM_DEVICE_IGNORE}="1", \
    SYMLINK+="stlinkv1_%n"

SUBSYSTEMS=="usb", ATTRS{idVendor}=="0483", ATTRS{idProduct}=="3748", \
    MODE="660", GROUP="uucp", TAG+="uaccess", ENV{ID_MM_DEVICE_IGNORE}="1", \
    SYMLINK+="stlinkv2_%n"

SUBSYSTEMS=="usb", ATTRS{idVendor}=="0483", ATTRS{idProduct}=="374b", \
    MODE="660", GROUP="uucp", TAG+="uaccess", ENV{ID_MM_DEVICE_IGNORE}="1", \
    SYMLINK+="stlinkv2-1_%n"

SUBSYSTEMS=="usb", ATTRS{idVendor}=="0483", ATTRS{idProduct}=="3752", \
    MODE="660", GROUP="uucp", TAG+="uaccess", ENV{ID_MM_DEVICE_IGNORE}="1", \
    SYMLINK+="stlinkv2-1_%n"

SUBSYSTEMS=="usb", ATTRS{idVendor}=="0483", ATTRS{idProduct}=="374d", \
    MODE="660", GROUP="uucp", TAG+="uaccess", ENV{ID_MM_DEVICE_IGNORE}="1", \
    SYMLINK+="stlinkv3loader_%n"

SUBSYSTEMS=="usb", ATTRS{idVendor}=="0483", ATTRS{idProduct}=="374e", \
    MODE="660", GROUP="uucp", TAG+="uaccess", ENV{ID_MM_DEVICE_IGNORE}="1", \
    SYMLINK+="stlinkv3_%n"

SUBSYSTEMS=="usb", ATTRS{idVendor}=="0483", ATTRS{idProduct}=="374f", \
    MODE="660", GROUP="uucp", TAG+="uaccess", ENV{ID_MM_DEVICE_IGNORE}="1", \
    SYMLINK+="stlinkv3_%n"

SUBSYSTEMS=="usb", ATTRS{idVendor}=="0483", ATTRS{idProduct}=="3753", \
    MODE="660", GROUP="uucp", TAG+="uaccess", ENV{ID_MM_DEVICE_IGNORE}="1", \
    SYMLINK+="stlinkv3_%n"

SUBSYSTEMS=="usb", ATTRS{idVendor}=="0483", ATTRS{idProduct}=="3754", \
    MODE="660", GROUP="uucp", TAG+="uaccess", ENV{ID_MM_DEVICE_IGNORE}="1", \
    SYMLINK+="stlinkv3_%n"

SUBSYSTEMS=="usb", ATTRS{idVendor}=="0483", ATTRS{idProduct}=="3755", \
    MODE="660", GROUP="uucp", TAG+="uaccess", ENV{ID_MM_DEVICE_IGNORE}="1", \
    SYMLINK+="stlinkv3loader_%n"

SUBSYSTEMS=="usb", ATTRS{idVendor}=="0483", ATTRS{idProduct}=="3757", \
    MODE="660", GROUP="uucp", TAG+="uaccess", ENV{ID_MM_DEVICE_IGNORE}="1", \
    SYMLINK+="stlinkv3_%n"
"""


def run():
    """开启/关闭 ST-LINK udev 规则（uucp 组 + uaccess ACL）。"""
    def installed():
        return Shell.ok(f"test -e {shlex.quote(STLINK_RULES)}")

    def reload_udev():
        ok, out = Shell.sudo("udevadm control --reload-rules")
        if not ok:
            return False, Shell.brief(out)
        ok, out = Shell.sudo("udevadm trigger --action=change --subsystem-match=usb")
        if not ok:
            return False, Shell.brief(out)
        return True

    idx = _pick_toggle(
        "ST-LINK 探针权限（udev）/ ST-LINK Probe Access (udev)", installed(),
        "启用规则 / Enable", "停用并删除规则 / Disable")
    if idx is None:
        return CANCELLED

    if idx == 0:
        def install_rules():
            if not Shell.which("udevadm"):
                return False, "未找到 udevadm / udevadm not found"
            Shell.sudo_write(STLINK_RULES, STLINK_RULES_CONTENT)
            ok, cur = Shell.sudo_capture(f"cat {STLINK_RULES}")
            if not ok or 'ATTRS{idVendor}=="0483"' not in cur or 'GROUP="uucp"' not in cur:
                return False, "规则写入校验失败 / rules not written"
            return True

        ok = TaskView.run("编程初始化 · ST-LINK udev 规则 / ST-LINK udev Rules", [
            ("写入 /etc/udev/rules.d/99-stlink.rules", install_rules),
            ("重载 udev 并触发 USB 规则 / reload udev rules", reload_udev),
        ])
        if ok:
            Status.set("✅ ST-LINK udev 规则已启用，重新插拔探针后生效 / enabled — replug the probe")
        else:
            Status.set("❌ 启用 ST-LINK udev 规则失败 / failed")
        return ok

    def remove_rules():
        if not Shell.which("udevadm"):
            return False, "未找到 udevadm / udevadm not found"
        if installed():
            ok, out = Shell.sudo(f"rm -f {shlex.quote(STLINK_RULES)}")
            if not ok:
                return False, Shell.brief(out)
        if installed():
            return False, "规则文件未删除 / rules not removed"
        return True

    ok = TaskView.run("编程初始化 · ST-LINK udev 规则 / ST-LINK udev Rules", [
        ("删除 /etc/udev/rules.d/99-stlink.rules", remove_rules),
        ("重载 udev 并触发 USB 规则 / reload udev rules", reload_udev),
    ])
    if ok:
        Status.set("✅ ST-LINK udev 规则已停用并删除，重新插拔探针后生效 / disabled — replug the probe")
    else:
        Status.set("❌ 停用 ST-LINK udev 规则失败 / failed")
    return ok
