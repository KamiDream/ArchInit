"""显卡驱动步骤。"""
import re

from ...model import CANCELLED
from ...picker import Picker
from ...shell import Shell
from ...status import Status
from ...taskview import TaskView

def run():
    ok = TaskView.run("显卡驱动 · Intel 核显 / Intel Integrated Graphics", [
        ("安装 mesa / vulkan-intel / intel-media-driver / mesa-utils",
         lambda: Shell.pacman("mesa vulkan-intel intel-media-driver mesa-utils")),
    ])
    Status.set("✅ Intel 核显驱动已就绪（已装的包自动跳过）/ ready — installed packages skipped" if ok
               else "❌ Intel 核显驱动安装失败 / install failed")
    return ok
