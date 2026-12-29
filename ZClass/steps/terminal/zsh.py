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
    def set_shell():
        # 用 usermod 代替 chsh，避免在界面里弹出密码提示。
        # 用户名必须在 Python 里取好：命令跑在 sudo 里，$(whoami) 会变成 root。
        return Shell.sudo(f"usermod --shell /usr/bin/zsh {shlex.quote(USER)}")

    def kitty_cursor():
        os.makedirs(os.path.join(HOME, ".config/kitty"), exist_ok=True)
        kitty_conf = os.path.join(HOME, ".config/kitty/kitty.conf")
        if "cursor_trail" in Shell.read_file(kitty_conf):
            return True
        Shell.write_file(kitty_conf,
                         "\ncursor_trail 2\n"
                         "cursor_blink_interval 0.5\n"
                         "cursor_stop_blinking_after 0\n",
                         append=True)
        return True

    ok = TaskView.run("终端美化 · 启用 Zsh / Enable Zsh Shell", [
        ("安装 zsh + zsh-completions", lambda: Shell.pacman("zsh zsh-completions")),
        ("把默认 shell 改为 zsh / set default shell", set_shell),
        ("写入 Kitty 光标配置 / kitty cursor settings", kitty_cursor),
    ])
    Status.set("✅ Zsh 已启用（重新登录后生效）/ enabled — re-login to apply" if ok
               else "❌ Zsh 配置失败 / failed")
    return ok
