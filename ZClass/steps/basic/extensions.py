"""基础初始化步骤。"""
import os
import re
import shutil

from ...config import HOME, ROOT_DIR
from ...shell import Shell
from ...status import Status
from ...taskview import TaskView

def run():
    def default_fm():
        rc, out = Shell.capture_all(
            "xdg-mime default dev.duxlabs.files.desktop inode/directory 2>/dev/null || true")
        return rc == 0, Shell.brief(out)

    def setup_udiskie():
        ok, out = Shell.pacman("udiskie gvfs")
        if not ok:
            return False, Shell.brief(out)
        os.makedirs(os.path.join(HOME, ".config/systemd/user"), exist_ok=True)
        Shell.write_file(os.path.join(HOME, ".config/systemd/user/udiskie.service"),
                         "[Unit]\n"
                         "Description=udiskie auto-mounter\n"
                         "\n"
                         "[Service]\n"
                         "ExecStart=/usr/bin/udiskie\n"
                         "Restart=on-failure\n"
                         "\n"
                         "[Install]\n"
                         "WantedBy=default.target\n")
        rc1, out1 = Shell.capture_all("systemctl --user daemon-reload")
        rc2, out2 = Shell.capture_all("systemctl --user enable --now udiskie.service")
        return (rc1 == 0 and rc2 == 0), Shell.brief(out1 + out2)

    def set_locale():
        ok, out = Shell.sudo("sed -i 's/^#zh_CN.UTF-8/zh_CN.UTF-8/' /etc/locale.gen")
        if not ok:
            return False, Shell.brief(out)
        ok, out = Shell.sudo("locale-gen")
        if not ok:
            return False, Shell.brief(out)
        return Shell.sudo("localectl set-locale LANG=zh_CN.UTF-8")

    def xdg_dirs():
        ok, out = Shell.pacman("xdg-user-dirs")
        if not ok:
            return False, Shell.brief(out)
        os.makedirs(os.path.join(HOME, ".config"), exist_ok=True)
        Shell.write_file(os.path.join(HOME, ".config/user-dirs.dirs"),
                         "# This file is written by ArchInit (archinit.py)\n"
                         "# XDG user directories with English names\n"
                         "# System locale remains Chinese (zh_CN.UTF-8)\n"
                         "#\n"
                         'XDG_DESKTOP_DIR="$HOME/Desktop"\n'
                         'XDG_DOWNLOAD_DIR="$HOME/Downloads"\n'
                         'XDG_TEMPLATES_DIR="$HOME/Templates"\n'
                         'XDG_PUBLICSHARE_DIR="$HOME/Public"\n'
                         'XDG_DOCUMENTS_DIR="$HOME/Documents"\n'
                         'XDG_MUSIC_DIR="$HOME/Music"\n'
                         'XDG_PICTURES_DIR="$HOME/Pictures"\n'
                         'XDG_VIDEOS_DIR="$HOME/Videos"\n'
                         'XDG_PROJECTS_DIR="$HOME/Projects"\n')
        for d in ("Desktop", "Downloads", "Templates", "Public", "Documents",
                  "Music", "Pictures", "Videos", "Projects"):
            os.makedirs(os.path.join(HOME, d), exist_ok=True)
        Shell.capture_all("xdg-user-dirs-update 2>/dev/null || true")
        return True

    ok = TaskView.run("基础初始化 · 系统拓展组件 / System Extensions", [
        ("安装 fastfetch / fcitx5 / fuse2 / vim / firefox / udisks2",
         lambda: Shell.pacman("fastfetch fcitx5-im fcitx5-rime fuse2 vim firefox "
                              "udisks2")),
        ("设 dux-files 为默认文件管理器 / set default file manager", default_fm),
        ("安装自动挂载 udiskie + gvfs 并启用服务 / auto-mounter", setup_udiskie),
        ("启用中文 locale（zh_CN.UTF-8）/ enable locale", set_locale),
        ("安装中文字体与 Nerd 字体 / CJK + Nerd fonts",
         lambda: Shell.pacman("wqy-microhei noto-fonts-cjk "
                              "ttf-jetbrains-mono-nerd noto-fonts-emoji "
                              "inter-font")),
        ("配置 XDG 用户目录为英文名 / English XDG dirs", xdg_dirs),
    ])
    Status.set("✅ 系统拓展组件已就绪 / extensions ready" if ok
               else "❌ 拓展组件安装失败 / failed")
    return ok
