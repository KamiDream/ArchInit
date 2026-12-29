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
    def check_conf():
        if not os.path.isfile(LY_CONF):
            return False, "缺少 /etc/ly/config.ini（先跑上一步安装）/ config missing"
        return True

    def write_art():
        """生成 KamiDream 艺术字并装到 /etc/ly/kamidream.dur。"""
        try:
            data = _kamidream_dur()
        except (OSError, ValueError) as exc:
            return False, f"生成艺术字失败 / render failed: {exc}"
        tmp = os.path.join(tempfile.gettempdir(), "kamidream.dur")
        try:
            with open(tmp, "wb") as fh:
                fh.write(data)
        except OSError as exc:
            return False, str(exc)
        ok, out = Shell.sudo(f"install -Dm644 {tmp} {DUR_PATH}")
        return ok, Shell.brief(out)

    def write_theme():
        ok, cur = Shell.sudo_capture(f"cat {LY_CONF}")
        if not ok or not cur.strip():
            return False, "无法读取 /etc/ly/config.ini / cannot read config"
        text = cur
        try:
            box_v = int(_ini_get(cur, "margin_box_v", "1"))
        except ValueError:
            box_v = 1
        rows, _ = _layout(box_v)
        missing = []
        for key, value in _theme(rows, box_v):
            text, hit = _ini_set(text, key, value)
            if not hit:
                missing.append(key)
        okw, errw = _write(LY_CONF, text)
        if not okw:
            return False, Shell.brief(errw)
        if missing:
            return True, "跳过未知键 / unknown keys: " + ", ".join(missing)
        return True

    def tune_console():
        """放大控制台字体（艺术字/登录框跟着变大）并改调色板（写进 startup.sh）。"""
        width = _screen_mode()[0]
        n = _font_doublings(width)
        ok, cur = Shell.sudo_capture(f"cat {LY_STARTUP}")
        text = cur if ok else "#!/bin/sh\n"
        text = _strip_block(text, FONT_BEGIN, FONT_END)
        text = _strip_block(text, PALETTE_BEGIN, PALETTE_END)
        text = text.rstrip("\n") + "\n\n"
        if n:
            text += (f"{FONT_BEGIN}\n"
                     f"# 屏幕宽 {width}px -> 控制台字体放大 {n} 次（默认 8x16）\n"
                     "if command -v setfont >/dev/null 2>&1; then\n"
                     "    setfont -16 2>/dev/null\n"
                     "    i=0\n"
                     f"    while [ $i -lt {n} ]; do setfont -d 2>/dev/null || break;"
                     " i=$((i+1)); done\n"
                     "fi\n"
                     f"{FONT_END}\n")
        text += (f"{PALETTE_BEGIN}\n"
                 "# 12 号（亮蓝）-> Kami 淡蓝，13 号（亮品红）-> Dream 淡粉；\n"
                 "# 这样 16 色 TTY 也能画出带颜色的 Character art。\n"
                 f"{PALETTE_BLOCK}"
                 f"{PALETTE_END}\n")
        okw, errw = _write(LY_STARTUP, text)
        if not okw:
            return False, Shell.brief(errw)
        # 文件是 ly 的 start_cmd，必须可执行（新建时 tee 会给 644）
        okc, outc = Shell.sudo(f"chmod 755 {LY_STARTUP}")
        return okc, Shell.brief(outc)

    def drop_old_font_unit():
        """清掉早期两版留下的字体调节（关机复位单元 / 开机放大 drop-in）。"""
        changed = False
        if os.path.exists(OLD_FONT_UNIT_PATH):
            Shell.sudo(f"systemctl disable {OLD_FONT_UNIT}")
            Shell.sudo(f"rm -f {OLD_FONT_UNIT_PATH}")
            changed = True
        if os.path.isdir(OLD_FONT_DROPIN_DIR):
            Shell.sudo(f"rm -rf {OLD_FONT_DROPIN_DIR}")
            changed = True
        if changed:
            Shell.sudo("systemctl daemon-reload")
        return True

    def switch_service():
        ok, msg = enable_dm(LY_UNIT)
        if not ok:
            return False, msg
        # tty1 上的 getty 会和 ly 抢屏幕，禁用掉
        if Shell.ok("systemctl is-enabled getty@tty1"):
            Shell.sudo("systemctl disable getty@tty1")
        return True

    def verify():
        if not Shell.ok(f"grep -q '^animation = dur_file' {LY_CONF}"):
            return False, "动画未设为 dur_file / animation not set"
        if not Shell.ok(f"test -f {DUR_PATH}"):
            return False, f"缺少 {DUR_PATH} / art file missing"
        if not Shell.ok(f"grep -q '{PALETTE_BEGIN}' {LY_STARTUP}"):
            return False, "调色板脚本未写入 / palette hook missing"
        if not Shell.ok(f"systemctl is-enabled {LY_UNIT}"):
            return False, "ly 未设为开机启动 / not enabled"
        return True

    ok = TaskView.run("登录管理器 · 配置并启用 / Configure & enable", [
        ("检查 /etc/ly/config.ini", check_conf),
        ("生成 KamiDream 艺术字 / render art", write_art),
        ("写入主题（dur_file + 淡蓝边框 + 时钟）/ write theme", write_theme),
        ("调色板 + 放大字体 / console font & palette", tune_console),
        ("清理旧的字体调节 / drop old font tweaks", drop_old_font_unit),
        ("启用 ly、停用其它登录器 / switch service", switch_service),
        ("校验配置 / verify", verify),
    ])
    Status.set("✅ 已启用 ly，重启后生效 / reboot to apply" if ok
               else "❌ 启用失败 / failed")
    return ok
