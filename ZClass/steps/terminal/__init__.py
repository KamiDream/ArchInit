"""终端美化步骤。"""

from .zsh import run as _zsh
from .antidote import run as _antidote
from .starship import run as _starship
from .fastfetch_config import run as _fastfetch_config
from .fastfetch_startup import run as _fastfetch_startup
from .kitty_opacity import run as _kitty_opacity

class TerminalSteps:
    zsh = staticmethod(_zsh)
    antidote = staticmethod(_antidote)
    starship = staticmethod(_starship)
    fastfetch_config = staticmethod(_fastfetch_config)
    fastfetch_startup = staticmethod(_fastfetch_startup)
    kitty_opacity = staticmethod(_kitty_opacity)
