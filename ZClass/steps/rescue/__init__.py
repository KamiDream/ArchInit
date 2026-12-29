"""分类：救援模式 / Rescue Mode。"""

from ..patch.timeshift import restore as _restore_timeshift
from .bootloader import run as _bootloader
from .initramfs import run as _initramfs
from .keyring import run as _keyring
from .mirrors import run as _mirrors
from .offline_bootloader import run as _offline_bootloader
from .pacman_lock import run as _pacman_lock


class RescueSteps:
    clear_pacman_lock = staticmethod(_pacman_lock)
    refresh_mirrors = staticmethod(_mirrors)
    rebuild_keyring = staticmethod(_keyring)
    regenerate_initramfs = staticmethod(_initramfs)
    update_bootloader = staticmethod(_bootloader)
    update_bootloader_offline = staticmethod(_offline_bootloader)
    restore_timeshift = staticmethod(_restore_timeshift)
