"""分类：编程初始化 / Coding Setup。"""
import os
import shlex

from ..config import HOME, USER
from ..model import CANCELLED
from ..picker import Picker
from ..shell import Shell
from ..status import Status
from ..taskview import TaskView

STM32_BACKEND = "/usr/bin/stm32cubemx"
STLINK_RULES = "/etc/udev/rules.d/99-stlink.rules"
PLATFORMIO_UDEV_URL = (
    "https://raw.githubusercontent.com/platformio/platformio-core/develop/"
    "platformio/assets/system/99-platformio-udev.rules"
)
PLATFORMIO_UDEV_PATH = "/etc/udev/rules.d/99-platformio-udev.rules"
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
STM32_WRAPPER = """#!/bin/sh
# STM32CubeMX launcher for non-reparenting Wayland compositors (niri, sway, ...).
# STM32CubeMX 6.x uses Java Swing/AWT: without this variable AWT assumes a
# reparenting window manager and the Swing content pane keeps its initial size
# (~1430x780), leaving a clipped UI in small tiles or blank margins in big windows.

_JAVA_AWT_WM_NONREPARENTING=1
export _JAVA_AWT_WM_NONREPARENTING

APP=${STM32CUBEMX_BIN:-/usr/bin/stm32cubemx}
[ -x "$APP" ] || { echo "stm32cubemx: $APP not found (is the stm32cubemx package installed?)" >&2; exit 1; }
exec "$APP" "$@"
"""


def _pick_toggle(title, current, on_label, off_label):
    """弹出启用/停用选择；返回 0(启用)、1(停用) 或 None(取消)。"""
    rows = [(on_label, ""), (off_label, "")]
    subtitle = (
        f"当前状态 / Current: {'已启用 / enabled' if current else '未启用 / disabled'}"
        " · Enter 确认 · Esc 取消 / Enter to confirm, Esc to cancel")
    idx = Picker.choose(title, rows, initial=0, subtitle=subtitle)
    return idx if isinstance(idx, int) else None


class CodingSteps:
    @classmethod
    def git_init(cls):
        """配置 Git 用户名/邮箱，并生成 ed25519 SSH 密钥对（无口令）。"""
        if not Shell.which("git"):
            Status.set("❌ 未安装 git，请先安装 git / git not installed")
            return False

        cur_name = Shell.capture("git config --global user.name 2>/dev/null").strip()
        cur_email = Shell.capture("git config --global user.email 2>/dev/null").strip()

        name = Picker.prompt(
            "Git 用户名 / Git user.name",
            initial=cur_name,
            subtitle="git config --global user.name · Enter 保存 · Esc 取消 / "
                     "Enter to save, Esc to cancel")
        if name is None:
            return CANCELLED
        name = name.strip()
        if not name:
            Status.set("❌ Git 用户名不能为空 / Git user.name cannot be empty")
            return False

        email = Picker.prompt(
            "Git 邮箱 / Git user.email",
            initial=cur_email,
            subtitle="git config --global user.email · 同时作为 SSH 公钥注释 / "
                     "also used as the SSH key comment")
        if email is None:
            return CANCELLED
        email = email.strip()
        if not email or "@" not in email:
            Status.set("❌ 请输入有效的邮箱 / please enter a valid email")
            return False

        ssh_dir = os.path.join(HOME, ".ssh")
        key_path = os.path.join(ssh_dir, "id_ed25519")
        pub_path = key_path + ".pub"
        state = {"existed": False}

        def config_git():
            rc1, out1 = Shell.capture_all(
                f"git config --global user.name {shlex.quote(name)}")
            rc2, out2 = Shell.capture_all(
                f"git config --global user.email {shlex.quote(email)}")
            if rc1 != 0 or rc2 != 0:
                return False, Shell.brief(out1 + out2)
            got_name = Shell.capture("git config --global user.name").strip()
            got_email = Shell.capture("git config --global user.email").strip()
            if got_name != name or got_email != email:
                return False, "git 配置校验失败 / verification failed"
            return True

        def gen_key():
            if os.path.isfile(key_path):
                state["existed"] = True
                return True
            os.makedirs(ssh_dir, mode=0o700, exist_ok=True)
            try:
                os.chmod(ssh_dir, 0o700)
            except OSError:
                pass
            ok, out = Shell.quiet(
                "ssh-keygen -q -t ed25519 -C " + shlex.quote(email) +
                " -f " + shlex.quote(key_path) + " -N ''")
            if not ok:
                return False, Shell.brief(out)
            if not (os.path.isfile(key_path) and os.path.isfile(pub_path)):
                return False, "密钥文件未生成 / key files missing"
            return True

        ok = TaskView.run("编程初始化 · Git / Git Setup", [
            ("写入 Git 用户名与邮箱 / set git user.name & user.email", config_git),
            ("生成 SSH 公钥与私钥（ed25519）/ generate SSH key", gen_key),
        ])
        if ok:
            key_msg = "已存在，未覆盖" if state["existed"] else "已生成"
            Status.set(f"✅ Git 已配置（{name} <{email}>），~/.ssh/id_ed25519 {key_msg} / configured")
        else:
            Status.set("❌ Git 初始化失败 / failed")
        return ok

    @classmethod
    def serial_access(cls):
        """开启/关闭当前用户的串口权限（uucp 组）。"""
        if not Shell.ok("getent group uucp >/dev/null 2>&1"):
            Status.set("❌ 系统中没有 uucp 组 / uucp group missing")
            return False

        def in_uucp():
            groups = Shell.capture(f"id -nG {shlex.quote(USER)}").split()
            return "uucp" in groups

        currently_in = in_uucp()
        rows = [
            ("开启串口权限 / Enable",
             "将当前用户加入 uucp 组 / add current user to uucp"),
            ("关闭串口权限 / Disable",
             "将当前用户移出 uucp 组 / remove current user from uucp"),
        ]
        subtitle = (
            f"当前状态 / Current: {'已在 uucp 组 / in uucp' if currently_in else '不在 uucp 组 / not in uucp'}"
            " · Enter 确认 · Esc 取消 / Enter to confirm, Esc to cancel")
        idx = Picker.choose("串口权限（uucp 组）/ Serial Port Access", rows,
                            initial=0, subtitle=subtitle)
        if not isinstance(idx, int):
            return CANCELLED

        if idx == 0:
            def enable():
                if in_uucp():
                    return True
                ok, out = Shell.sudo(f"usermod -aG uucp {shlex.quote(USER)}")
                if not ok:
                    return False, Shell.brief(out)
                if not in_uucp():
                    return False, "加入 uucp 组校验失败 / verification failed"
                return True

            ok = TaskView.run("编程初始化 · 串口权限 / Serial Port", [
                ("将当前用户加入 uucp 组 / add user to uucp", enable),
            ])
            Status.set("✅ 串口权限已开启（加入 uucp 组），重新登录后生效 / enabled — re-login to apply"
                       if ok else "❌ 开启串口权限失败 / failed")
            return ok

        def disable():
            if not in_uucp():
                return True
            ok, out = Shell.sudo(f"gpasswd -d {shlex.quote(USER)} uucp")
            if not ok:
                return False, Shell.brief(out)
            if in_uucp():
                return False, "移出 uucp 组校验失败 / verification failed"
            return True

        ok = TaskView.run("编程初始化 · 串口权限 / Serial Port", [
            ("将当前用户移出 uucp 组 / remove user from uucp", disable),
        ])
        Status.set("✅ 串口权限已关闭（移出 uucp 组），重新登录后生效 / disabled — re-login to apply"
                   if ok else "❌ 关闭串口权限失败 / failed")
        return ok

    @classmethod
    def stm32cubemx_fix(cls):
        """开启/关闭 STM32CubeMX（Java Swing/AWT）的 _JAVA_AWT_WM_NONREPARENTING 永久修复。"""
        wrapper = os.path.join(HOME, ".local/bin/stm32cubemx")
        desktop = os.path.join(HOME, ".local/share/applications/stm32cubemx.desktop")

        def refresh_desktop_db():
            if Shell.which("update-desktop-database"):
                Shell.capture_all(
                    f"update-desktop-database {shlex.quote(os.path.dirname(desktop))} "
                    "2>/dev/null || true")

        def install_wrapper():
            if not os.path.isfile(STM32_BACKEND):
                return False, (f"未找到 {STM32_BACKEND}，请先安装 stm32cubemx 包 / "
                               "stm32cubemx not installed")
            os.makedirs(os.path.dirname(wrapper), exist_ok=True)
            Shell.write_file(wrapper, STM32_WRAPPER)
            os.chmod(wrapper, 0o755)
            return True

        def install_desktop():
            os.makedirs(os.path.dirname(desktop), exist_ok=True)
            icon = ("/usr/share/pixmaps/stm32cubemx.png"
                    if os.path.isfile("/usr/share/pixmaps/stm32cubemx.png") else "stm32cubemx")
            Shell.write_file(
                desktop,
                "[Desktop Entry]\n"
                "Type=Application\n"
                "Name=STM32CubeMX\n"
                "GenericName=configuration tool for STM32 microcontrollers\n"
                "Comment=graphical software configuration tool for STM32 microcontrollers "
                "that allows generating C initialization code\n"
                f"Icon={icon}\n"
                f"Exec={wrapper} %F\n"
                "Terminal=false\n"
                "Categories=Development;IDE;\n"
                "StartupNotify=false\n")
            refresh_desktop_db()
            if Shell.which("desktop-file-validate"):
                rc, out = Shell.capture_all(f"desktop-file-validate {shlex.quote(desktop)}")
                if rc != 0:
                    return False, Shell.brief(out)
            return True

        def verify():
            if not os.access(wrapper, os.X_OK):
                return False, "wrapper 不可执行 / wrapper not executable"
            rc, out = Shell.capture_all(f"STM32CUBEMX_BIN=/usr/bin/env {shlex.quote(wrapper)}")
            if rc != 0 or "_JAVA_AWT_WM_NONREPARENTING=1" not in out:
                return False, "AWT 环境变量未注入 / env var not passed"
            if not os.path.isfile(desktop):
                return False, "desktop 覆盖文件缺失 / desktop override missing"
            if f"Exec={wrapper}" not in Shell.read_file(desktop):
                return False, "desktop 文件未指向 wrapper / desktop Exec mismatch"
            return True

        installed = os.path.isfile(wrapper) or os.path.isfile(desktop)
        idx = _pick_toggle(
            "STM32CubeMX 修复（AWT）/ STM32CubeMX AWT Fix", installed,
            "启用修复 / Enable", "停用修复（删除文件，恢复原样）/ Disable")
        if idx is None:
            return CANCELLED

        if idx == 0:
            ok = TaskView.run("编程初始化 · STM32CubeMX 修复 / STM32CubeMX Fix", [
                ("安装 wrapper ~/.local/bin/stm32cubemx", install_wrapper),
                ("安装 desktop 覆盖 ~/.local/share/applications/stm32cubemx.desktop", install_desktop),
                ("校验修复 / verify", verify),
            ])
            if ok:
                Status.set("✅ STM32CubeMX 修复已启用，重启启动器或重新登录后生效 / enabled")
            else:
                Status.set("❌ 启用 STM32CubeMX 修复失败 / failed")
            return ok

        def remove_files():
            for path in (wrapper, desktop):
                try:
                    os.remove(path)
                except FileNotFoundError:
                    pass
                except OSError as e:
                    return False, str(e)
            # 只删除我们自己创建且已为空的目录，保留其它内容
            apps_dir = os.path.dirname(desktop)
            try:
                entries = os.listdir(apps_dir)
            except OSError:
                entries = []
            if any(e.endswith(".desktop") for e in entries):
                refresh_desktop_db()
            else:
                # update-desktop-database 会生成缓存文件；若无其它 desktop 条目，
                # 停用后把缓存和空目录一并清掉，恢复原样
                for cache in ("mimeinfo.cache", "intent.cache"):
                    try:
                        os.remove(os.path.join(apps_dir, cache))
                    except OSError:
                        pass
            dirs = (
                os.path.dirname(wrapper),
                apps_dir,
                os.path.dirname(os.path.dirname(desktop)),
                os.path.dirname(os.path.dirname(wrapper)),
            )
            for d in dirs:
                if d.startswith(HOME + os.sep):
                    try:
                        os.rmdir(d)
                    except OSError:
                        pass
            return True

        def verify_removed():
            if os.path.exists(wrapper) or os.path.exists(desktop):
                return False, "文件仍存在 / files still exist"
            return True

        ok = TaskView.run("编程初始化 · STM32CubeMX 修复 / STM32CubeMX Fix", [
            ("删除 wrapper 与 desktop 覆盖 / remove wrapper & desktop override", remove_files),
            ("校验已恢复原样 / verify removal", verify_removed),
        ])
        if ok:
            Status.set("✅ STM32CubeMX 修复已停用并删除，重启启动器或重新登录后生效 / disabled")
        else:
            Status.set("❌ 停用 STM32CubeMX 修复失败 / failed")
        return ok

    @classmethod
    def stlink_udev(cls):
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

    @classmethod
    def platformio_udev(cls):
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
