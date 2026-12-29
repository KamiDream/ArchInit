"""基础初始化步骤。"""
import os
import re
import shutil

from ...config import HOME, ROOT_DIR
from ...shell import Shell
from ...status import Status
from ...taskview import TaskView


from .common import _aur

def run():
    ok = TaskView.run("基础初始化 · dux-files 文件管理器 / Dux Files", [
        ("安装 dux-files-bin（AUR，Wayland 文件管理器）/ install dux-files-bin",
         lambda: _aur("dux-files-bin")),
    ])
    Status.set("✅ dux-files-bin 已安装 / installed" if ok
               else "❌ dux-files-bin 安装失败 / failed")
    return ok
