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
    zshrc = os.path.join(HOME, ".zshrc")
    first = ""
    if os.path.isfile(zshrc):
        with open(zshrc, encoding="utf-8") as f:
            first = f.readline().rstrip("\n")

    if re.fullmatch(r"\s?fastfetch", first):
        lines = Shell.read_file(zshrc).splitlines(keepends=True)[1:]
        Shell.write_file(zshrc, "".join(lines))
        Status.set("✅ 已关闭 fastfetch 开机自启 / startup disabled")
    else:
        if not os.path.isfile(zshrc):
            open(zshrc, "a").close()
        Shell.write_file(zshrc, " fastfetch\n" + Shell.read_file(zshrc))
        Status.set("✅ 已开启 fastfetch 开机自启 / startup enabled")
    return True
