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
    def check_zsh():
        if Shell.which("zsh"):
            return True
        return False, "未安装 zsh，请先执行「启用 Zsh 终端」/ zsh not installed"

    def copy_config():
        os.makedirs(os.path.join(HOME, ".config"), exist_ok=True)
        src = os.path.join(ROOT_DIR, "starship/starship.toml")
        if not os.path.isfile(src):
            return False, "缺少 starship/starship.toml"
        shutil.copyfile(src, os.path.join(HOME, ".config/starship.toml"))
        return True

    def add_init():
        zshrc = os.path.join(HOME, ".zshrc")
        txt = Shell.read_file(zshrc)
        txt = re.sub(r'^eval "\$\(starship init zsh\)"\n?', "", txt, flags=re.MULTILINE)
        Shell.write_file(zshrc, txt)
        Shell.write_file(zshrc, '\n# Starship 提示符\neval "$(starship init zsh)"\n', append=True)
        return True

    ok = TaskView.run("终端美化 · Starship 提示符 / Starship Prompt", [
        ("检查 zsh / check zsh", check_zsh),
        ("安装 starship", lambda: Shell.pacman("starship")),
        ("复制 starship.toml / copy config", copy_config),
        ("写入 ~/.zshrc 初始化 / append init", add_init),
    ])
    Status.set("✅ Starship 已配置（󰄛 ❯ Catppuccin Macchiato）/ configured" if ok
               else "❌ Starship 配置失败 / failed")
    return ok
