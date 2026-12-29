"""基础初始化步骤。"""
import os
import re
import shutil

from ...config import HOME, ROOT_DIR
from ...shell import Shell
from ...status import Status
from ...taskview import TaskView

def run():
    def disable_reflector():
        """关闭 reflector 自动更新，避免它覆盖手动写入的镜像源。"""
        ok, out = Shell.sudo(
            "systemctl disable --now reflector.service reflector.timer 2>/dev/null || true")
        return ok, Shell.brief(out)

    def set_cernet_mirror():
        """写入教育网联合镜像站（mirrors.cernet.edu.cn）。"""
        Shell.sudo_write(
            "/etc/pacman.d/mirrorlist",
            "Server = https://mirrors.cernet.edu.cn/archlinux/$repo/os/$arch\n")
        ok, cur = Shell.sudo_capture("cat /etc/pacman.d/mirrorlist")
        if not ok or "mirrors.cernet.edu.cn" not in cur:
            return False, "镜像源未写入 / mirrorlist not written"
        return True

    def enable_multilib():
        return Shell.sudo(
            "sed -i '/^#\\[multilib\\]/,/^#Include/ s/^#//' /etc/pacman.conf")

    def add_archlinuxcn():
        if Shell.ok("grep -q '^\\[archlinuxcn\\]' /etc/pacman.conf"):
            return True
        rc, out = Shell.capture_all(
            "sudo -n tee -a /etc/pacman.conf <<'EOF'\n"
            "\n[archlinuxcn]\n"
            "Server = https://mirrors.ustc.edu.cn/archlinuxcn/$arch\n"
            "Server = https://mirrors.tuna.tsinghua.edu.cn/archlinuxcn/$arch\n"
            "Server = https://mirrors.hit.edu.cn/archlinuxcn/$arch\n"
            "Server = https://repo.huaweicloud.com/archlinuxcn/$arch\n"
            "EOF")
        if rc != 0:
            return False, Shell.brief(out)
        if not Shell.ok("grep -q '^\\[archlinuxcn\\]' /etc/pacman.conf"):
            return False, "仓库未写入 / repo not written"
        return True

    ok = TaskView.run("基础初始化 · AUR 助手 / AUR Helper", [
        ("关闭 reflector 自动更新 / disable reflector", disable_reflector),
        ("配置教育网联合镜像站 / configure CERNET mirror", set_cernet_mirror),
        ("启用 [multilib] 仓库 / enable multilib", enable_multilib),
        ("添加 [archlinuxcn] 仓库 / add archlinuxcn repo", add_archlinuxcn),
        ("安装 archlinuxcn-keyring",
         lambda: Shell.pacman("archlinuxcn-keyring", "-Sy --needed --noconfirm")),
        ("安装 base-devel / yay / paru / clash-verge-rev",
         lambda: Shell.pacman("base-devel yay paru clash-verge-rev")),
        ("系统更新（pacman -Syyu）/ system upgrade",
         lambda: Shell.pacman("", "-Syyu --noconfirm")),
    ])
    Status.set("✅ AUR 助手已就绪 / AUR helper ready" if ok
               else "❌ AUR 助手配置失败 / failed")
    return ok
