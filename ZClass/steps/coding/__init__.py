"""编程初始化步骤。"""

from .git_init import run as _git_init
from .serial_access import run as _serial_access
from .stm32cubemx import run as _stm32cubemx
from .stlink_udev import run as _stlink_udev
from .platformio_udev import run as _platformio_udev

class CodingSteps:
    git_init = staticmethod(_git_init)
    serial_access = staticmethod(_serial_access)
    stm32cubemx_fix = staticmethod(_stm32cubemx)
    stlink_udev = staticmethod(_stlink_udev)
    platformio_udev = staticmethod(_platformio_udev)
