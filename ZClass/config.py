"""项目路径、品牌常量与全局环境设置。"""
import getpass
import os
import pwd

# 项目根目录（ZClass/ 的上一级），用于定位 fastfetch/ starship/ fcitx5/ 等配置目录
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOME = os.path.expanduser("~")


def _current_user():
    """当前登录用户。

    注意：不能用 `$(whoami)` —— 那些命令是跑在 `sudo ... script -qec` 里的，
    展开后是 root，会把 root 的 shell / 附加组 / faillock 改掉。
    """
    sudo_user = os.environ.get("SUDO_USER")
    if sudo_user:
        return sudo_user
    try:
        return pwd.getpwuid(os.getuid()).pw_name
    except KeyError:
        return getpass.getuser()


USER = _current_user()

# 品牌标识：Kami(淡蓝) + Dream(淡粉)
BRAND_LEFT = "Kami"
BRAND_RIGHT = "Dream"

# 减少按 ESC 时的卡顿：ncurses 默认等待 1000ms 判断是否为转义序列开头。
# 需在 curses 初始化前设置。
os.environ.setdefault("ESCDELAY", "25")
