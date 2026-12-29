"""显卡驱动步骤。"""
import re

from ...model import CANCELLED
from ...picker import Picker
from ...shell import Shell
from ...status import Status
from ...taskview import TaskView

def run():
    ok = TaskView.run("显卡驱动 · AMD 核显 / AMD Integrated Graphics", [
        ("安装 mesa / vulkan-radeon / libva-mesa-driver / mesa-utils",
         lambda: Shell.pacman("mesa vulkan-radeon libva-mesa-driver mesa-utils")),
    ])
    Status.set("✅ AMD 核显驱动已就绪（已装的包自动跳过）/ ready — installed packages skipped" if ok
               else "❌ AMD 核显驱动安装失败 / install failed")
    return ok
