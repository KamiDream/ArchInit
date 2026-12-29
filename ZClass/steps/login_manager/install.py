"""登录管理器步骤。"""
import gzip
import json
import os
import subprocess
import tempfile

from ...model import CANCELLED
from ...picker import Picker
from ...shell import Shell
from ...status import Status
from ...taskview import TaskView


from .common import LY_CONF, LY_UNIT, ART_TEXT, ART_SCALE_X, ART_SCALE_Y, ART_GLYPH_W, ART_GLYPH_H, ART_ROWS, CELL_W, CELL_H, ART_KAMI, ART_DREAM, DUR_PATH, THEME_KAMI_RGB, THEME_DREAM_RGB, GLYPHS, _kamidream_art, _kamidream_dur, LY_STARTUP, FONT_BEGIN, FONT_END, PALETTE_BEGIN, PALETTE_END, OLD_FONT_UNIT, OLD_FONT_UNIT_PATH, OLD_FONT_DROPIN_DIR, PALETTE_BLOCK, _screen_mode, _font_doublings, _screen_cells, DEFAULT_ART_OFFSET, _art_offset, _layout, _theme, _strip_block, DM_RIVALS, DM_ALIAS, _write, _ini_set, _ini_get, enabled_dm, alias_unit, clear_stale_alias, enable_dm

def run():
    ok = TaskView.run("登录管理器 · 安装 ly / Install ly", [
        ("安装 ly / pacman -S ly", lambda: Shell.pacman("ly")),
    ])
    Status.set("✅ ly 已安装 / installed" if ok
               else "❌ 安装失败 / install failed")
    return ok
