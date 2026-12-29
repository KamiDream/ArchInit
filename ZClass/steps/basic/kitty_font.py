"""基础初始化步骤。"""
import os
import re
import shutil

from ...config import HOME, ROOT_DIR
from ...shell import Shell
from ...status import Status
from ...taskview import TaskView

def run():
    """一步到位设好 JetBrains Mono Nerd Font（不再跑交互式 kitten choose-fonts）。

    以前用 `kitten choose-fonts` 交互式选字体，但那个全屏界面在 TTY（纯控制台）里
    会卡死（Enter 不生效、q 也退不出去），所以改成：装包 + 直接写 font_family。
    """
    kitty_conf = os.path.join(HOME, ".config/kitty/kitty.conf")
    family = "JetBrainsMono Nerd Font Mono"   # 等宽变体，图标和文字同宽不串列

    def install_font():
        return Shell.pacman("kitty ttf-jetbrains-mono-nerd")

    def write_conf():
        os.makedirs(os.path.dirname(kitty_conf), exist_ok=True)
        txt = Shell.read_file(kitty_conf)
        # 删掉旧的 font_family（choose-fonts 可能写过好几次），再追加新的一行
        txt = re.sub(r"^font_family\s+.*\n?", "", txt, flags=re.MULTILINE)
        if txt and not txt.endswith("\n"):
            txt += "\n"
        Shell.write_file(kitty_conf, txt + f"font_family {family}\n")
        return True

    ok = TaskView.run("基础初始化 · Kitty 字体 / Kitty Font", [
        ("安装 kitty + ttf-jetbrains-mono-nerd", install_font),
        ("写入 font_family / write kitty.conf", write_conf),
    ])
    Status.set(f"✅ Kitty 字体已设为 {family}，重启 Kitty 生效 / restart Kitty to apply"
               if ok else "❌ 字体配置失败 / failed")
    return ok
