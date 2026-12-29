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
    """改登录框上方的信息行（config.ini 的 initial_info_text，默认是主机名）。"""
    ok, cur = Shell.sudo_capture(f"cat {LY_CONF}")
    current = _ini_get(cur if ok else "", "initial_info_text", "null")
    res = Picker.prompt(
        "登录信息行 / Info line",
        initial="" if current in ("null", "") else current,
        subtitle="显示在登录框上方；留空保存则恢复为主机名 · Enter 保存 · Esc 取消 / "
                 "shown above the box; save empty to fall back to the hostname")
    if res is None:
        return CANCELLED

    text = res.strip()
    ok2, cur2 = Shell.sudo_capture(f"cat {LY_CONF}")
    if not ok2 or not cur2.strip():
        Status.set("❌ 无法读取 /etc/ly/config.ini")
        return False
    new, hit = _ini_set(cur2, "initial_info_text", text if text else "null")
    if not hit:
        Status.set("❌ config.ini 里没有 initial_info_text 键 / key missing")
        return False
    okw, errw = _write(LY_CONF, new)
    if okw:
        Status.set("✅ 信息行已更新，重新登录生效 / updated — applies at next logout")
        return True
    Status.set(f"❌ 写入失败 / failed: {Shell.brief(errw)}")
    return False
