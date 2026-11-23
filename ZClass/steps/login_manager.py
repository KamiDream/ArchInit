"""分类：登录管理器 / Login Manager（ly）。

ly 是跑在 TTY 上的 TUI 显示管理器：依赖只有 pam / libxcb，包里就一个二进制，
支持 24-bit 真彩、会话列表、关机/重启快捷键（动画可选 matrix / doom / .dur 字符画）。
配置文件是 /etc/ly/config.ini，服务是模板单元 ly@ttyN.service。
"""
import gzip
import json
import os
import subprocess
import tempfile

from ..model import CANCELLED
from ..picker import Picker
from ..shell import Shell
from ..status import Status
from ..taskview import TaskView

LY_CONF = "/etc/ly/config.ini"
LY_UNIT = "ly@tty1"                      # 模板单元：跑在 tty1（原来的 greetd 位置）
# KamiDream 块字符艺术字（写进 /etc/ly/kamidream.dur，由 ly 的 dur_file 动画渲染）。
# 颜色取值思路：TTY 只有 16 色调色板，ly 发 24 位色后内核会就近量化到最近的一格。
# 所以艺术字用「亮蓝 #5F5FFF / 亮品红 #FF5FD7」——它们在默认调色板和改写后的
# 调色板里都稳定落到 12 / 13 号，再把这两格改成品牌色（见 PALETTE_BLOCK），
# 于是 Kami 显示淡蓝 #87AFFF、Dream 显示淡粉 #D75F87。
# 顺带：万一以后内核支持真彩，这两个色也只是更艳一点的蓝 / 粉，不会串成白色。
ART_TEXT = "KamiDream"
# 控制台字体放大过一次后字符格是 16x32（仍然是 1:2），所以一个点阵像素要画成
# 2 格宽 x 1 格高，屏幕上才是正方形（2x2 会变成 2 宽 x 4 高，整行字被纵向拉长）。
ART_SCALE_X = 2
ART_SCALE_Y = 1
ART_GLYPH_W = 5         # 单字母点阵宽（列）
ART_GLYPH_H = 7         # 单字母点阵高（行）
ART_ROWS = ART_GLYPH_H * ART_SCALE_Y     # 艺术字占几行（7）
CELL_W = 8              # 默认控制台字符格 8x16（default8x16）
CELL_H = 16
ART_KAMI = 63           # 256 色号：#5F5FFF（hex cube 的亮蓝）
ART_DREAM = 206         # 256 色号：#FF5FD7（hex cube 的亮品红）
DUR_PATH = "/etc/ly/kamidream.dur"
# 品牌色：控制台调色板 12 / 13 号（亮蓝 / 亮品红）会被改写为这两个值
THEME_KAMI_RGB = "87afff"
THEME_DREAM_RGB = "d75f87"

# 5x7 点阵，只包含 KamiDream 用到的字母
GLYPHS = {
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "a": ["00000", "00000", "01110", "00001", "01111", "10001", "01111"],
    "m": ["00000", "00000", "11011", "10101", "10101", "10001", "10001"],
    "i": ["00100", "00000", "01100", "00100", "00100", "00100", "01110"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "r": ["00000", "00000", "10110", "11001", "10000", "10000", "10000"],
    "e": ["00000", "00000", "01110", "10001", "11111", "10000", "01110"],
}


def _kamidream_art():
    """渲染成 (行文本列表, 每列颜色码)。行按 y 自上而下，颜色按 x 从左到右。"""
    cols, owners = [], []
    for idx, ch in enumerate(ART_TEXT):
        glyph = GLYPHS[ch]
        for x in range(ART_GLYPH_W):
            cols.append([glyph[y][x] == "1" for y in range(ART_GLYPH_H)])
            owners.append(ART_KAMI if idx < 4 else ART_DREAM)
        if idx != len(ART_TEXT) - 1:
            cols.append([False] * ART_GLYPH_H)
            owners.append(ART_KAMI if idx < 3 else ART_DREAM)

    lines = []
    for y in range(ART_GLYPH_H):
        row = "".join(("█" * ART_SCALE_X if cols[x][y] else " " * ART_SCALE_X)
                      for x in range(len(cols)))
        lines.extend([row] * ART_SCALE_Y)

    colors = []
    for x in range(len(cols)):
        colors.extend([owners[x]] * ART_SCALE_X)
    return lines, colors


def _kamidream_dur():
    """生成 .dur（gzip + JSON，durdraw formatVersion 7，colorFormat 256）。

    注意 ly 取色是 colorMap[x][y]（外层是列、内层是行），和 contents 的
    [y][x] 是转置关系；写反了 ly 会越界 panic。
    """
    lines, colors = _kamidream_art()
    frame = {
        "frameNumber": 1,
        "delay": 0,
        "contents": lines,
        "colorMap": [[[colors[x], 0] for _ in lines] for x in range(len(colors))],
    }
    movie = {"DurMovie": {
        "formatVersion": 7,
        "colorFormat": "256",
        "preferredFont": "fixed",
        "encoding": "utf-8",
        "name": "KamiDream",
        "artist": "ArchInit",
        "framerate": 1.0,
        "sizeX": len(lines[0]),
        "sizeY": len(lines),
        "extra": None,
        "frames": [frame],
    }}
    return gzip.compress(json.dumps(movie, ensure_ascii=False).encode("utf-8"))


# ly 的界面尺寸都是字符格，所以放大控制台字体 = 整体等比放大（艺术字也跟着变大）。
# 代价：字体是 VT 的属性，会一直留到重启 —— 开机日志是小字、关机日志是大字。
LY_STARTUP = "/etc/ly/startup.sh"
FONT_BEGIN = "# >>> ArchInit console font >>>"
FONT_END = "# <<< ArchInit console font <<<"
PALETTE_BEGIN = "# >>> ArchInit console palette >>>"
PALETTE_END = "# <<< ArchInit console palette <<<"
# 早期两版留下的东西（关机复位字体单元 / 开机放大字体 drop-in），再跑一次配置步骤时清掉
OLD_FONT_UNIT = "archinit-console-font.service"
OLD_FONT_UNIT_PATH = "/etc/systemd/system/" + OLD_FONT_UNIT
OLD_FONT_DROPIN_DIR = "/etc/systemd/system/systemd-vconsole-setup.service.d"

# 写进 startup.sh：把 TTY 调色板 12/13 号换成品牌色。
# OSC P 是 Linux 控制台改调色板的转义序列（ESC ] P n rrggbb），n 是十六进制的一位。
# 直接写 /dev/tty：ly 的 start_cmd 由 systemd 拉起，stdout 可能被重定向到 journal。
PALETTE_BLOCK = (
    "if [ -w /dev/tty ]; then\n"
    f"    printf '\\033]Pc{THEME_KAMI_RGB}\\033]Pd{THEME_DREAM_RGB}' > /dev/tty\n"
    "fi\n")


def _screen_mode():
    """主显示器的物理分辨率 (宽, 高)；拿不到返回 (0, 0)。"""
    rc, out = Shell.capture_all("niri msg outputs 2>/dev/null")
    if rc == 0:
        for line in out.splitlines():
            line = line.strip()
            if line.startswith("Current mode:"):
                try:
                    mode = line.split()[2].split("@")[0]
                    w, h = mode.split("x")[:2]
                    return int(w), int(h)
                except (IndexError, ValueError):
                    pass
    rc, out = Shell.capture_all(
        "cat /sys/class/drm/card*-*/modes 2>/dev/null | head -1")
    try:
        w, h = out.strip().split("x")[:2]
        return int(w), int(h)
    except (AttributeError, IndexError, ValueError):
        return 0, 0


def _font_doublings(width):
    """按屏幕宽度决定控制台字体放大几次（默认 8x16）。

    2880 → 不放大只有 360 列太密，放大一次（16x32）后 180 列刚好；1080p 保持默认。
    """
    if width <= 0:
        return 0
    if width <= 2200:
        return 0
    if width <= 3400:
        return 1
    return 2


def _screen_cells(width, height):
    """控制台一屏多少字符格（算上 startup.sh 里的字体放大）。"""
    if width <= 0 or height <= 0:
        return 0, 0
    scale = 2 ** _font_doublings(width)
    return width // (CELL_W * scale), height // (CELL_H * scale)


# 写进 config.ini 的外观设置。只改“已存在”的键：不同 ly 版本的键名会变，
# 凭空加键 ly 不认、还会报错，所以缺键就跳过。
DEFAULT_ART_OFFSET = 9   # 拿不到分辨率时的兜底：上边缘与登录框之间偏下一点


def _art_offset(rows, box_v=1):
    """艺术字上沿离屏幕上边第几行：放在上边缘和登录框之间、略偏下。

    ly 把登录框垂直居中，框高 = 7 + 2 * margin_box_v；艺术字占 ART_ROWS 行。
    框顶 = (rows - 框高) // 2，艺术字顶 = (框顶 - ART_ROWS) // 2 + 1
    （+1 就是“中间偏下一点”）。
    """
    if rows <= 0:
        return DEFAULT_ART_OFFSET
    box_top = (rows - (7 + 2 * box_v)) // 2
    return max(1, (box_top - ART_ROWS) // 2 + 1)


def _layout(box_v=1):
    """当前屏幕下的 (字符行数, 艺术字 y 偏移)。"""
    width, height = _screen_mode()
    _, rows = _screen_cells(width, height)
    return rows, _art_offset(rows, box_v)


def _theme(rows, box_v=1):
    return (
        ("animation", "dur_file"),           # 用 .dur 画 KamiDream 艺术字
        ("dur_file_path", DUR_PATH),
        ("dur_offset_alignment", "topcenter"),
        ("dur_y_offset", str(_art_offset(rows, box_v))),
        ("hide_version_string", "true"),     # 左上角的 "ly 1.4.x" 会压住艺术字
        ("full_color", "true"),              # 必须开：256 色 .dur 在 8 色模式下会被拒绝
        ("clear_password", "true"),          # 密码错一次就清空输入框，方便重输
        ("blank_box", "true"),               # 登录框保留自己的底色（false 才透明）
        ("border_fg", "0x0087AFFF"),         # KamiDream 淡蓝
        ("box_title", "null"),               # 艺术字已经写了，不再重复标题
        ("clock", "%H:%M"),
    )


def _strip_block(text, begin, end):
    if begin not in text:
        return text
    head, rest = text.split(begin, 1)
    if end in rest:
        _, tail = rest.split(end, 1)
        return head + tail
    return head
DM_RIVALS = ("lightdm", "greetd", "sddm", "gdm")
DM_ALIAS = "/etc/systemd/system/display-manager.service"


def _write(path, content):
    """以 root 写入文件（非交互），返回 (ok, 错误信息)。"""
    r = subprocess.run(["sudo", "-n", "tee", path], input=content, text=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, check=False)
    return r.returncode == 0, (r.stderr or "").strip()


def _ini_set(text, key, value):
    """把 config.ini 里已存在的 key 改成 value，返回 (新文本, 是否命中)。"""
    lines = text.splitlines()
    for i, line in enumerate(lines):
        stripped = line.strip()
        if stripped.startswith("#") or "=" not in stripped:
            continue
        if stripped.split("=", 1)[0].strip() == key:
            lines[i] = f"{key} = {value}"
            return "\n".join(lines) + "\n", True
    return text, False


def _ini_get(text, key, default=""):
    """读取 config.ini 里的 key（不做类型解析，原样返回）。"""
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("#") or "=" not in stripped:
            continue
        k, v = stripped.split("=", 1)
        if k.strip() == key:
            return v.strip()
    return default


def enabled_dm():
    """返回当前已启用的登录管理器单元名；一个都没有返回 None。"""
    for unit in (LY_UNIT, "ly@tty2", "greetd", "sddm", "gdm"):
        if Shell.ok(f"systemctl is-enabled {unit}"):
            return unit
    return None


def alias_unit():
    """display-manager.service 指向的单元文件名；软链不存在/无效返回 None。

    注意不能用 `readlink -f` 直接判断存在性：它对不存在的路径会原样打印路径并返回 0，
    会把 “路径自己” 当成指向。
    """
    if not os.path.lexists(DM_ALIAS):
        return None
    rc, out = Shell.capture_all(f"readlink -f {DM_ALIAS}")
    name = os.path.basename(out.strip()) if rc == 0 and out.strip() else ""
    if name == os.path.basename(DM_ALIAS):
        return None
    return name or None


def clear_stale_alias(unit):
    """清掉 display-manager.service 指向别的登录器的软链，返回 (ok, 说明)。

    graphical.target 带 `Wants=display-manager.service`，软链指谁谁就会在开机时
    被拉起来。ly 的单元没有 `Alias=display-manager.service`（只有
    `WantedBy=multi-user.target`），所以 `systemctl enable ly@tty1` 不会接管这张
    软链 —— 旧的 greetd / lightdm 软链留着，就会两个登录器一起抢 tty1。
    """
    want = f"{unit}.service"
    name = alias_unit()
    if name is None or name == want:
        return True, ""
    ok, out = Shell.sudo(f"rm -f {DM_ALIAS}")
    if not ok:
        return False, Shell.brief(out)
    Shell.sudo("systemctl daemon-reload")
    return True, ""


def enable_dm(unit, rivals=DM_RIVALS):
    """启用某个登录管理器，返回 (ok, 说明)。

    即使目标已经 enabled 也要把对手停用：它们的 `display-manager.service` 软链
    还在的话，graphical.target 会顺着软链把旧登录器一起拉起来。
    启用失败则把对手启用回去，避免机器开机没有登录器。
    """
    disabled = []
    for other in rivals:
        if other != unit and Shell.ok(f"systemctl is-enabled {other}"):
            Shell.sudo(f"systemctl disable {other}")
            disabled.append(other)

    if not Shell.ok(f"systemctl is-enabled {unit}"):
        ok, out = Shell.sudo(f"systemctl enable {unit}")
        if not ok:
            for other in reversed(disabled):
                Shell.sudo(f"systemctl enable {other}")
            return False, Shell.brief(out)

    return clear_stale_alias(unit)


class LoginManagerSteps:
    @classmethod
    def install(cls):
        ok = TaskView.run("登录管理器 · 安装 ly / Install ly", [
            ("安装 ly / pacman -S ly", lambda: Shell.pacman("ly")),
        ])
        Status.set("✅ ly 已安装 / installed" if ok
                   else "❌ 安装失败 / install failed")
        return ok

    @classmethod
    def enable(cls):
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

    @classmethod
    def info_text(cls):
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
