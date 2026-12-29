"""辅助工具步骤。"""

from .hide_launchers import run as _hide_launchers
from .initramfs import run as _initramfs
from .keyring import run as _keyring
from .mirrors import run as _mirrors
from .pacman_lock import run as _pacman_lock
from .pkgtrack import run as _pkgtrack
from .timeshift import run as _timeshift
from .update import run as _update
from .uu import run as _uu


class PatchSteps:
    uu = staticmethod(_uu)
    timeshift = staticmethod(_timeshift)
    uninstall_by_txn = staticmethod(_pkgtrack)
    hide_dependency_launchers = staticmethod(_hide_launchers)
    clear_pacman_lock = staticmethod(_pacman_lock)
    refresh_mirrors = staticmethod(_mirrors)
    rebuild_keyring = staticmethod(_keyring)
    regenerate_initramfs = staticmethod(_initramfs)
    update_archinit = staticmethod(_update)
