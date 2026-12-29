"""终端美化步骤。"""
import os
import re
import shlex
import shutil

from ...config import HOME, ROOT_DIR, USER
from ...model import CANCELLED
from ...picker import Picker
from ...shell import Shell
from ...status import Status
from ...taskview import TaskView

def run():
    def copy_config():
        dst = os.path.join(HOME, ".config/fastfetch")
        src = os.path.join(ROOT_DIR, "fastfetch")
        if not os.path.isdir(src):
            return False, "缺少 fastfetch 配置目录 / config dir missing"
        os.makedirs(dst, exist_ok=True)
        shutil.copytree(src, dst, dirs_exist_ok=True)
        return True

    ok = TaskView.run("终端美化 · fastfetch 配置 / fastfetch Config", [
        ("复制 fastfetch 配置到 ~/.config/fastfetch", copy_config),
    ])
    Status.set("✅ fastfetch 配置已复制 / config copied" if ok
               else "❌ fastfetch 配置失败 / failed")
    return ok
