"""辅助工具步骤。"""

from .hide_launchers import run as _hide_launchers
from .pkgtrack import run as _pkgtrack
from .timeshift import run as _timeshift
from .update import run as _update
from .uu import run as _uu


class PatchSteps:
    uu = staticmethod(_uu)
    timeshift = staticmethod(_timeshift)
    uninstall_by_txn = staticmethod(_pkgtrack)
    hide_dependency_launchers = staticmethod(_hide_launchers)
    update_archinit = staticmethod(_update)
