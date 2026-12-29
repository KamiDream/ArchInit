"""基础初始化步骤。"""
import os
import re
import shutil

from ...config import HOME, ROOT_DIR
from ...shell import Shell
from ...status import Status
from ...taskview import TaskView

def _aur(pkg):
    """用 yay / paru 安装（静默、无 tty），返回 (ok, 说明)。"""
    helper = "yay" if Shell.which("yay") else ("paru" if Shell.which("paru") else "")
    if not helper:
        return False, "未检测到 yay/paru / AUR helper missing"
    ok, out = Shell.quiet_user(f"{helper} -S --needed --noconfirm {pkg}")
    return ok, Shell.brief(out)
