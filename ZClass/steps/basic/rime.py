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
    def copy_config():
        os.makedirs(os.path.join(HOME, ".local/share/fcitx5/rime"), exist_ok=True)
        src = os.path.join(ROOT_DIR, "fcitx5/default.custom.yaml")
        if not os.path.isfile(src):
            return False, "缺少 fcitx5/default.custom.yaml / config missing"
        shutil.copyfile(src, os.path.join(HOME, ".local/share/fcitx5/rime/default.custom.yaml"))
        return True

    ok = TaskView.run("基础初始化 · 雾凇拼音 / Rime-ice Input Method", [
        ("安装 rime-ice-pinyin-git（AUR）", lambda: _aur("rime-ice-pinyin-git")),
        ("复制 Fcitx5 雾凇拼音配置 / copy config", copy_config),
    ])
    Status.set("✅ 雾凇拼音已安装，重新登录或部署 Fcitx5 后生效 / re-login to apply" if ok
               else "❌ 雾凇拼音配置失败 / failed")
    return ok
