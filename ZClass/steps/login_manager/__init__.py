"""登录管理器步骤。"""

from .install import run as _install
from .enable import run as _enable
from .info_text import run as _info_text

class LoginManagerSteps:
    install = staticmethod(_install)
    enable = staticmethod(_enable)
    info_text = staticmethod(_info_text)
