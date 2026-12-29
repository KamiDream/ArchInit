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


STM32_BACKEND = "/usr/bin/stm32cubemx"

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


def run():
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
