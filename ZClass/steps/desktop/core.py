"""桌面 / Shell 安装步骤。"""
import os
import re

from ...config import HOME
from ...model import CANCELLED
from ...picker import Picker
from ...shell import Shell
from ...status import Status
from ...taskview import TaskView

def run():
    def hide_nautilus():
        """把 xdg-desktop-portal-gnome 依赖带进来的 Nautilus 从启动菜单隐藏。

        nautilus 是 xdg-desktop-portal-gnome 的硬依赖，不能卸载；
        在用户级 applications 目录写同名 .desktop 覆盖 NoDisplay=true。
        """
        path = os.path.join(HOME, ".local/share/applications/org.gnome.Nautilus.desktop")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        Shell.write_file(path,
                         "[Desktop Entry]\n"
                         "Type=Application\n"
                         "Name=Files\n"
                         "NoDisplay=true\n")
        return True

    ok = TaskView.run("桌面安装 · niri 核心组件 / Core Components", [
        ("安装 niri 合成器 / install niri",
         lambda: Shell.pacman("niri")),
        ("安装 kimageformats / power-profiles-daemon / cava",
         lambda: Shell.pacman("kimageformats power-profiles-daemon cava")),
        ("安装 xdg-desktop-portal-gnome",
         lambda: Shell.pacman("xdg-desktop-portal-gnome")),
        ("隐藏启动菜单里的 Nautilus / hide Nautilus from launcher", hide_nautilus),
        ("安装密钥库 / gnome-keyring / libsecret / seahorse",
         lambda: Shell.pacman("gnome-keyring libsecret seahorse")),
    ])
    Status.set("✅ niri 核心组件已安装（密钥库重新登录后自动启动）/ installed" if ok
               else "❌ core 组件安装失败 / install failed")
    return ok
