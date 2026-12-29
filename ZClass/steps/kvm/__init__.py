"""分类：KVM 安装 / KVM Install。"""

from .install import run as _install


class KvmSteps:
    install = staticmethod(_install)
