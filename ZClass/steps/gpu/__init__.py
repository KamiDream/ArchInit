"""显卡驱动步骤。"""

from .nvidia import run as _nvidia
from .intel import run as _intel
from .amd import run as _amd

class GpuSteps:
    nvidia = staticmethod(_nvidia)
    intel = staticmethod(_intel)
    amd = staticmethod(_amd)
