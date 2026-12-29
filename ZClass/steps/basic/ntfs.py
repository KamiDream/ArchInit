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
    ok = TaskView.run("基础初始化 · NTFS 增强工具 / NTFS Enhanced Tools", [
        ("安装 ntfsprogs-plus（AUR）", lambda: _aur("ntfsprogs-plus")),
    ])
    Status.set("✅ ntfsprogs-plus 已安装（ntfsfix/ntfsundelete/ntfsdump）" if ok
               else "❌ 安装失败，请先完成 AUR 助手步骤 / failed — run AUR step first")
    return ok
