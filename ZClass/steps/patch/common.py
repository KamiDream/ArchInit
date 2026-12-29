"""辅助工具公共组件。"""
from ...picker import Picker


def confirm(title, subtitle):
    """二次确认，默认选中「否 / No」。"""
    rows = [
        ("否 / No", "取消操作"),
        ("是 / Yes", "确认执行"),
    ]
    idx = Picker.choose(title, rows, initial=0, show_filter=False,
                        subtitle=subtitle)
    return isinstance(idx, int) and idx == 1
