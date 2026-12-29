"""编程初始化步骤。"""
import os
import shlex

from ...config import HOME, USER
from ...model import CANCELLED
from ...picker import Picker
from ...shell import Shell
from ...status import Status
from ...taskview import TaskView

def _pick_toggle(title, current, on_label, off_label):
    """弹出启用/停用选择；返回 0(启用)、1(停用) 或 None(取消)。"""
    rows = [(on_label, ""), (off_label, "")]
    subtitle = f"当前状态 / Current: {'已启用 / enabled' if current else '未启用 / disabled'}"
    idx = Picker.choose(title, rows, initial=0, subtitle=subtitle, show_filter=False)
    return idx if isinstance(idx, int) else None
