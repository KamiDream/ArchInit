"""基础初始化步骤。"""

from .dux_files import run as _dux_files
from .extensions import run as _extensions
from .kitty_font import run as _kitty_font
from .aur import run as _aur
from .ntfs import run as _ntfs
from .rime import run as _rime

class BasicSteps:
    dux_files = staticmethod(_dux_files)
    extensions = staticmethod(_extensions)
    kitty_font = staticmethod(_kitty_font)
    aur = staticmethod(_aur)
    ntfs = staticmethod(_ntfs)
    rime = staticmethod(_rime)
