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
    kitty_conf = os.path.join(HOME, ".config/kitty/kitty.conf")
    if not os.path.isfile(kitty_conf):
        Status.set(f"❌ 未找到 {kitty_conf}，请先执行「启用 Zsh 终端」/ run Zsh step first")
        return False

    conf = Shell.read_file(kitty_conf)
    m = re.search(r"^background_opacity\s+([\d.]+)", conf, re.MULTILINE)
    current = m.group(1) if m else "未设置 / not set"

    rows = [
        ("0.6", "更透明 / more transparent"),
        ("0.7", ""),
        ("0.8", "默认 / default"),
        ("0.9", ""),
        ("1.0", "完全不透明 / opaque"),
    ]
    initial = next((i for i, (v, _) in enumerate(rows) if v == current), 2)
    idx = Picker.choose(f"Kitty 背景透明度 / Background opacity（当前 / current: {current}）",
                        rows, initial=initial)
    if not isinstance(idx, int):
        return CANCELLED

    value = rows[idx][0]
    if re.search(r"^background_opacity", conf, re.MULTILINE):
        conf = re.sub(r"^background_opacity\s+.*", f"background_opacity {value}",
                      conf, flags=re.MULTILINE)
        Shell.write_file(kitty_conf, conf)
    else:
        Shell.write_file(kitty_conf, f"background_opacity {value}\n", append=True)
    Status.set(f"✅ Kitty 背景透明度已设为 {value}，重启 Kitty 生效 / restart Kitty to apply")
    return True
