"""桌面 / Shell 安装步骤。"""

from .core import run as _core
from .register_dms import run as _register_dms
from .mandara import run as _mandara
from .noctalia import run as _noctalia

class DesktopSteps:
    core = staticmethod(_core)
    register_dms = staticmethod(_register_dms)
    install_mandara = staticmethod(_mandara)
    install_noctalia = staticmethod(_noctalia)
