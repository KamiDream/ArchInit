"""通用可上下选择的列表控件（curses），供需要交互选择的步骤使用。"""
import curses
import unicodedata
from typing import ClassVar


def _trunc(s, cells):
    """按显示宽度截断字符串，返回 (截断后文本, 实际占用宽度)。"""
    used = 0
    out = []
    for ch in s:
        cw = 2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1
        if used + cw > cells:
            break
        out.append(ch)
        used += cw
    return "".join(out), used


class FreeText(str):
    """选择器返回的特殊值：用户想把输入的文字直接当命令用（Tab 或无匹配时 Enter）。"""


class TextPrompt:
    """单行文本输入框（Enter 确认、Esc 取消），用于问候语这类自由文本。

    和 Picker 用同一套共享窗口机制，避免嵌套 initscr/endwin。
    返回输入的字符串（可能为空串）；取消返回 None。
    """

    SEQ: ClassVar = {
        "[A": "up", "OA": "up", "[B": "down", "OB": "down",
        "[C": "right", "OC": "right", "[D": "left", "OD": "left",
        "[H": "home", "OH": "home", "[1~": "home", "[7~": "home",
        "[F": "end", "OF": "end", "[4~": "end", "[8~": "end",
        "[3~": "delete",
    }

    def __init__(self, stdscr, title, initial="", subtitle="", notice=""):
        self.stdscr = stdscr
        self.title = title
        self.subtitle = subtitle
        self.notice = notice
        self.text = initial
        self.pos = len(initial)
        self.offset = 0          # 文本滚动偏移（按字符计）
        self.attr_warn = curses.A_BOLD

    # ── 绘制 ──
    def _put(self, y, x, text, attr=0, maxcells=None, fill=False):
        s = self.stdscr
        h, w = s.getmaxyx()
        if y < 0 or y >= h or x >= w - 1:
            return
        avail = w - 1 - x
        if maxcells is not None:
            avail = min(avail, maxcells)
        if avail <= 0:
            return
        text, used = _trunc(text, avail)
        if fill and used < avail:
            text += " " * (avail - used)
        try:
            s.addstr(y, x, text, attr)
        except curses.error:
            pass

    def _draw(self):
        s = self.stdscr
        s.erase()
        h, w = s.getmaxyx()
        if h < 6 or w < 30:
            self._put(0, 0, "窗口太小 / Terminal too small (need >= 30x6)", curses.A_BOLD)
            s.refresh()
            return

        y = 0
        self._put(y, 1, self.title, curses.A_BOLD)
        y += 1
        if self.subtitle:
            self._put(y, 1, self.subtitle)
            y += 1
        if self.notice:
            self._put(y, 1, self.notice, self.attr_warn)
            y += 1
        y += 1

        label = "输入 / Input >> "
        self._put(y, 1, label, curses.A_BOLD)
        # 标签含中文：列位置必须用显示宽度，不能用字符数
        label_w = _trunc(label, 1 << 20)[1]

        # 按显示宽度滚动，保证光标可见
        avail = max(4, w - 3 - label_w)
        while (self.offset < self.pos
               and _trunc(self.text[self.offset:self.pos], avail)[1] >= avail - 1):
            self.offset += 1
        self._put(y, 1 + label_w, self.text[self.offset:] + "  ")

        cursor_x = 1 + label_w + _trunc(self.text[self.offset:self.pos], avail)[1]
        try:
            s.move(y, min(cursor_x, w - 2))
            curses.curs_set(1)
        except curses.error:
            pass

        self._put(h - 2, 0, "═" * (w - 1))
        self._put(h - 1, 1, "Enter 保存  •  ←/→ 移动  •  Backspace 删除  •  Esc 取消")
        s.refresh()

    # ── 方向键解析 ──
    def _read_escape(self):
        self.stdscr.timeout(15)
        seq = ""
        try:
            while len(seq) < 4:
                try:
                    nxt = self.stdscr.get_wch()
                except curses.error:
                    break
                if isinstance(nxt, int):
                    return {curses.KEY_LEFT: "left", curses.KEY_RIGHT: "right",
                            curses.KEY_HOME: "home", curses.KEY_END: "end",
                            curses.KEY_DC: "delete", curses.KEY_BACKSPACE: "back"}.get(nxt)
                seq += nxt
                if seq in self.SEQ:
                    break
        finally:
            self.stdscr.timeout(40)
        if not seq:
            return "esc"
        return self.SEQ.get(seq)

    def run(self):
        self.stdscr.keypad(True)
        try:
            curses.set_escdelay(25)
        except (AttributeError, curses.error):
            pass
        self.stdscr.timeout(40)
        try:
            while True:
                self._draw()
                try:
                    ch = self.stdscr.get_wch()
                except curses.error:
                    continue

                if isinstance(ch, int):
                    action = {curses.KEY_ENTER: "enter", curses.KEY_BACKSPACE: "back",
                              curses.KEY_DC: "delete", curses.KEY_LEFT: "left",
                              curses.KEY_RIGHT: "right", curses.KEY_HOME: "home",
                              curses.KEY_END: "end"}.get(ch)
                elif ch == "\x1b":
                    action = self._read_escape()
                elif ch in ("\n", "\r"):
                    action = "enter"
                elif ch in ("\x7f", "\x08"):
                    action = "back"
                elif ch == "\x15":          # Ctrl-U 清空
                    self.text, self.pos, self.offset = "", 0, 0
                    continue
                elif ch.isprintable():
                    self.text = self.text[:self.pos] + ch + self.text[self.pos:]
                    self.pos += 1
                    self.notice = ""
                    continue
                else:
                    action = None

                if action == "enter":
                    return self.text
                if action == "esc":
                    return None
                if action == "back" and self.pos > 0:
                    self.text = self.text[:self.pos - 1] + self.text[self.pos:]
                    self.pos -= 1
                elif action == "delete" and self.pos < len(self.text):
                    self.text = self.text[:self.pos] + self.text[self.pos + 1:]
                elif action == "left":
                    self.pos = max(0, self.pos - 1)
                elif action == "right":
                    self.pos = min(len(self.text), self.pos + 1)
                if action == "home":
                    self.pos = 0
                elif action == "end":
                    self.pos = len(self.text)
                self.offset = min(self.offset, self.pos)
        finally:
            try:
                curses.curs_set(0)
                self.stdscr.timeout(-1)
            except curses.error:
                pass


def _wrap(s, cells):
    """按显示宽度折行；保留原文，返回行列表。"""
    lines = []
    cur = []
    used = 0
    for ch in s:
        cw = 2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1
        if used + cw > cells and cur:
            lines.append("".join(cur))
            cur = []
            used = 0
        cur.append(ch)
        used += cw
    lines.append("".join(cur))
    return lines or [""]


class Notice:
    """简单提示框：标题 + 多行消息 + 返回按钮（与 Picker 同主题，无过滤栏）。"""

    PAIR = 20
    PAIR_WARN = 21

    def __init__(self, stdscr, title, lines, button="返回 / Back"):
        self.stdscr = stdscr
        self.title = title
        self.lines = lines
        self.button = button

    def _init_colors(self):
        if not curses.has_colors():
            return
        try:
            curses.init_pair(self.PAIR, curses.COLOR_CYAN, -1)
            curses.init_pair(self.PAIR_WARN, curses.COLOR_YELLOW, -1)
            self.attr_sel = curses.color_pair(self.PAIR) | curses.A_REVERSE
            self.attr_warn = curses.color_pair(self.PAIR_WARN) | curses.A_BOLD
        except curses.error:
            self.attr_sel = curses.A_REVERSE
            self.attr_warn = curses.A_BOLD

    def _attr_sel(self):
        return getattr(self, "attr_sel", curses.A_REVERSE)

    def _put(self, y, x, text, attr=0, maxcells=None, fill=False):
        s = self.stdscr
        h, w = s.getmaxyx()
        if y < 0 or y >= h or x >= w - 1:
            return
        avail = w - 1 - x
        if maxcells is not None:
            avail = min(avail, maxcells)
        if avail <= 0:
            return
        text, used = _trunc(text, avail)
        if fill and used < avail:
            text += " " * (avail - used)
        try:
            s.addstr(y, x, text, attr)
        except curses.error:
            pass

    def _draw(self):
        s = self.stdscr
        s.erase()
        h, w = s.getmaxyx()
        if h < 6 or w < 30:
            self._put(0, 0, "窗口太小 / Terminal too small (need >= 30x6)", curses.A_BOLD)
            s.refresh()
            return
        y = 0
        if self.title:
            self._put(y, 1, self.title, curses.A_BOLD)
            y += 1
        for x in range(w - 1):
            self._put(y, x, "─")
        y += 1
        for raw in self.lines:
            for line in _wrap(raw, max(10, w - 4)):
                self._put(y, 1, line)
                y += 1
        y += 1
        self._put(y, 0, f" ▸ {self.button}", self._attr_sel(), maxcells=w - 1, fill=True)
        footer_y = h - 2
        self._put(footer_y, 0, "═" * (w - 1))
        self._put(footer_y + 1, 1, "Enter 返回  •  Esc 返回")
        s.refresh()

    def run(self):
        self.stdscr.keypad(True)
        try:
            curses.set_escdelay(25)
        except (AttributeError, curses.error):
            pass
        self._init_colors()
        try:
            curses.curs_set(0)
        except curses.error:
            pass
        self.stdscr.timeout(-1)
        try:
            while True:
                self._draw()
                try:
                    ch = self.stdscr.get_wch()
                except curses.error:
                    continue
                if isinstance(ch, int):
                    if ch == curses.KEY_ENTER:
                        return True
                    continue
                if ch in ("\n", "\r", "\x1b", " ", "q", "Q"):
                    return True
        except (KeyboardInterrupt, curses.error):
            return False


class Picker:
    PAIR = 20  # 与主界面配色对错开
    PAIR_WARN = 21
    last_query = ""  # 上一次选择器里的过滤词（供调用方记忆）
    _shared_stdscr = None  # 主界面调用 bind() 后，选择器复用它，不嵌套 initscr/endwin

    def __init__(self, stdscr, title, items, initial=0, query="", allow_free=False,
                 subtitle="", notice="", show_filter=True, multi=False, preselected=None):
        self.stdscr = stdscr
        self.title = title
        self.items = items  # [(主文本, 副文本), ...]
        self.query = query
        self.sel = 0
        self.offset = 0
        self.want = initial  # 初次显示的条目（items 下标），过滤后重新定位
        self.allow_free = allow_free  # 允许把输入内容当作“列表外的命令”
        self.subtitle = subtitle  # 标题下的一行说明
        self.notice = notice  # 黄色提示行（如“未找到该命令”）
        self.show_filter = show_filter  # False 时隐藏过滤行并忽略文字输入
        self.multi = multi  # True 时空格勾选/取消，Enter 返回勾选下标列表
        self.checked: set[int] = set(preselected or ())

    # ── 颜色 ──
    def _init_colors(self):
        if not curses.has_colors():
            return
        try:
            curses.start_color()
            curses.init_pair(self.PAIR, curses.COLOR_CYAN, -1)
            curses.init_pair(self.PAIR_WARN, curses.COLOR_YELLOW, -1)
            self.attr_sel = curses.color_pair(self.PAIR) | curses.A_REVERSE
            self.attr_warn = curses.color_pair(self.PAIR_WARN) | curses.A_BOLD
        except curses.error:
            self.attr_sel = curses.A_REVERSE
            self.attr_warn = curses.A_BOLD

    def _attr_sel(self):
        return getattr(self, "attr_sel", curses.A_REVERSE)

    def _attr_warn(self):
        return getattr(self, "attr_warn", curses.A_BOLD)

    # ── 过滤 ──
    def _matches(self):
        q = self.query.lower()
        if not q:
            return list(range(len(self.items)))
        out = []
        for i, (label, sub) in enumerate(self.items):
            if q in label.lower() or q in (sub or "").lower():
                out.append(i)
        return out

    # ── 绘制 ──
    def _draw(self, matches):
        s = self.stdscr
        s.erase()
        h, w = s.getmaxyx()
        if h < 8 or w < 30:
            self._put(0, 0, "窗口太小 / Terminal too small (need >= 30x8)", curses.A_BOLD)
            s.refresh()
            return

        y = 0
        self._put(y, 1, self.title, curses.A_BOLD)
        y += 1
        if self.subtitle:
            self._put(y, 1, self.subtitle)
            y += 1
        if self.show_filter:
            prompt = "过滤 / Filter: "
            self._put(y, 1, prompt + self.query + "_")
            count = f"{len(matches)}/{len(self.items)}"
            self._put(y, max(1, w - 2 - len(count)), count)
            y += 1
        for x in range(w - 1):
            self._put(y, x, "─")
        y += 1
        if self.notice:
            self._put(y, 1, self.notice, self._attr_warn())
            y += 1

        body_top = y
        footer_y = h - 2
        body_h = max(0, footer_y - body_top)

        if matches and body_h > 0:
            if self.sel < self.offset:
                self.offset = self.sel
            elif self.sel >= self.offset + body_h:
                self.offset = self.sel - body_h + 1
            self.offset = max(0, min(self.offset, max(0, len(matches) - body_h)))
            for row in range(body_h):
                fi = self.offset + row
                if fi >= len(matches):
                    break
                label, sub = self.items[matches[fi]]
                attr = self._attr_sel() if fi == self.sel else 0
                prefix = ""
                if self.multi:
                    prefix = "[x] " if matches[fi] in self.checked else "[ ] "
                text = f" {prefix}{label}"
                if sub:
                    text += f"  ({sub})"
                self._put(body_top + row, 0, text, attr, maxcells=w - 1,
                          fill=(fi == self.sel))
        elif body_h > 0 and not self.notice:
            if self.allow_free and self.query.strip():
                self._put(body_top, 1, f"无匹配，按 Enter/Tab 直接当命令用 / no match — Enter/Tab uses “{self.query.strip()}”",
                          curses.A_BOLD)
                self._put(body_top + 1, 1, "也可输入完整路径（如 /usr/bin/xxx）/ a full path works too")
            else:
                self._put(body_top, 1, "无匹配 / no match", curses.A_BOLD)

        if self.offset > 0:
            self._put(body_top, max(0, w - 2), "↑")
        if self.offset + body_h < len(matches):
            self._put(footer_y - 1, max(0, w - 2), "↓")

        self._put(footer_y, 0, "═" * (w - 1))
        if self.multi:
            hint = "↑/↓ 选择  •  空格勾选/取消  •  Enter 确认  •  Esc 取消"
            if self.show_filter:
                hint = "↑/↓ 选择  •  输入过滤  •  空格勾选/取消  •  Enter 确认  •  Esc 取消"
        elif self.allow_free:
            hint = "↑/↓ 选择  •  输入过滤  •  Tab 当命令用  •  Enter 确定  •  Esc 取消"
        elif self.show_filter:
            hint = "↑/↓ 选择  •  输入过滤  •  Enter 确定  •  Esc 取消"
        else:
            hint = "↑/↓ 选择  •  Enter 确定  •  Esc 取消"
        self._put(footer_y + 1, 1, hint)
        s.refresh()

    def _put(self, y, x, text, attr=0, maxcells=None, fill=False):
        s = self.stdscr
        h, w = s.getmaxyx()
        if y < 0 or y >= h or x >= w - 1:
            return
        avail = w - 1 - x
        if maxcells is not None:
            avail = min(avail, maxcells)
        if avail <= 0:
            return
        text, used = _trunc(text, avail)
        if fill and used < avail:
            text += " " * (avail - used)
        try:
            s.addstr(y, x, text, attr)
        except curses.error:
            pass

    # ── 按键解析（不依赖 terminfo 的方向键翻译）──
    SEQ: ClassVar[dict] = {
        "[A": "up", "OA": "up",
        "[B": "down", "OB": "down",
        "[5~": "pgup", "[6~": "pgdn",
        "[H": "home", "OH": "home", "[1~": "home", "[7~": "home",
        "[F": "end", "OF": "end", "[4~": "end", "[8~": "end",
    }

    def _read_escape(self):
        """ESC 之后读取并解析方向键序列；返回动作名，单独 ESC 返回 'esc'。"""
        self.stdscr.timeout(15)
        seq = ""
        try:
            while len(seq) < 4:
                try:
                    nxt = self.stdscr.get_wch()
                except curses.error:
                    break
                if isinstance(nxt, int):
                    return {curses.KEY_UP: "up", curses.KEY_DOWN: "down",
                            curses.KEY_PPAGE: "pgup", curses.KEY_NPAGE: "pgdn",
                            curses.KEY_HOME: "home", curses.KEY_END: "end"}.get(nxt)
                seq += nxt
                if seq in self.SEQ:
                    break
        finally:
            self.stdscr.timeout(40)
        if not seq:
            return "esc"
        return self.SEQ.get(seq)

    # ── 主循环 ──
    def run(self):
        try:
            curses.curs_set(0)
        except curses.error:
            pass
        self.stdscr.keypad(True)
        try:
            curses.set_escdelay(25)
        except (AttributeError, curses.error):
            pass
        self._init_colors()
        self.stdscr.timeout(40)

        while True:
            matches = self._matches()
            n = len(matches)
            if self.want is not None:
                # 首次：把上次选中的条目映射到当前（可能已过滤的）列表位置
                self.sel = matches.index(self.want) if self.want in matches else 0
                self.want = None
            if n:
                self.sel = max(0, min(self.sel, n - 1))
            else:
                self.sel = 0
            self._draw(matches)

            try:
                ch = self.stdscr.get_wch()
            except curses.error:
                continue

            if isinstance(ch, int):
                action = {curses.KEY_UP: "up", curses.KEY_DOWN: "down",
                          curses.KEY_PPAGE: "pgup", curses.KEY_NPAGE: "pgdn",
                          curses.KEY_HOME: "home", curses.KEY_END: "end",
                          curses.KEY_ENTER: "enter", curses.KEY_BACKSPACE: "back",
                          curses.KEY_DC: "back", curses.KEY_RESIZE: "resize",
                          curses.KEY_BTAB: "free"}.get(ch)
            elif ch == "\x1b":
                action = self._read_escape()
            elif ch == "\t":
                action = "free"
            elif ch in ("\n", "\r"):
                action = "enter"
            elif ch in ("\x7f", "\x08"):
                action = "back"
            elif ch == " " and self.multi:
                action = "toggle"
            elif ch.isprintable():
                if self.show_filter:
                    self.query += ch
                    self.notice = ""
                continue
            else:
                action = None

            if action == "up":
                self.sel -= 1
            elif action == "down":
                self.sel += 1
            elif action == "pgup":
                self.sel -= 10
            elif action == "pgdn":
                self.sel += 10
            elif action == "home":
                self.sel = 0
            elif action == "end":
                self.sel = n - 1 if n else 0
            elif action == "back":
                if self.show_filter:
                    self.query = self.query[:-1]
                    self.notice = ""
            elif action == "toggle":
                if self.multi and n:
                    item = matches[self.sel]
                    if item in self.checked:
                        self.checked.discard(item)
                    else:
                        self.checked.add(item)
                    self.notice = ""
            elif action == "resize":
                self.offset = 0
            elif action == "enter":
                if self.multi:
                    if self.checked:
                        return sorted(self.checked)
                    self.notice = "请至少勾选一项（Esc 取消）/ check at least one item (Esc to cancel)"
                elif n:
                    return matches[self.sel]
                elif self.allow_free and self.query.strip():
                    return FreeText(self.query)
            elif action == "free":
                if self.allow_free and self.query.strip():
                    return FreeText(self.query)
            elif action == "esc":
                return None

    # ── 对外接口 ──
    @classmethod
    def bind(cls, stdscr):
        """由主界面调用：让选择器复用主界面的窗口，避免嵌套 initscr/endwin 破坏终端状态。"""
        cls._shared_stdscr = stdscr

    @classmethod
    def choose(cls, title, items, initial=0, query="", allow_free=False,
               subtitle="", notice="", show_filter=True, multi=False, preselected=None):
        """弹出列表让用户上下选择；返回选中项下标、FreeText（输入内容当命令）或 None（取消）。

        initial:    初次高亮的条目下标（用于「返回时记住上次选择」）
        query:      初始过滤词（同样用于记忆）
        allow_free: 允许按 Tab（或无匹配时 Enter）把输入内容当作列表外的命令
        subtitle:   标题下方的说明行（显示在列表界面里，不直接打印到终端）
        notice:     黄色提示行（如“未找到命令”）；用户修改输入后自动清除
        multi:      True 时显示复选框，空格切换勾选，Enter 返回已勾选下标列表
        preselected: multi=True 时初始勾选的下标集合
        调用后可从 Picker.last_query 取到本次的过滤词。
        """
        if cls._shared_stdscr is not None:
            return cls._choose_shared(cls._shared_stdscr, title, items, initial, query,
                                      allow_free, subtitle, notice, show_filter, multi,
                                      preselected)
        return cls._choose_standalone(title, items, initial, query, allow_free,
                                      subtitle, notice, show_filter, multi, preselected)

    @classmethod
    def message(cls, title, lines, button="返回 / Back"):
        """弹出简单提示框（无过滤栏），Enter/Esc/q 返回。"""
        if isinstance(lines, str):
            lines = lines.splitlines()
        if cls._shared_stdscr is not None:
            stdscr = cls._shared_stdscr
            try:
                curses.reset_prog_mode()
                stdscr.clear()
                stdscr.refresh()
            except curses.error:
                pass
            try:
                return Notice(stdscr, title, lines, button).run()
            except (KeyboardInterrupt, curses.error):
                return False
            finally:
                try:
                    stdscr.timeout(-1)
                    curses.endwin()
                except curses.error:
                    pass

        def main(stdscr):
            return Notice(stdscr, title, lines, button).run()

        try:
            return curses.wrapper(main)
        except (KeyboardInterrupt, curses.error):
            return False

    @classmethod
    def prompt(cls, title, initial="", subtitle="", notice=""):
        """弹出单行输入框；返回输入的文本（可能为空串），取消返回 None。"""
        if cls._shared_stdscr is not None:
            stdscr = cls._shared_stdscr
            try:
                curses.reset_prog_mode()
                stdscr.clear()
                stdscr.refresh()
            except curses.error:
                pass
            tp = TextPrompt(stdscr, title, initial, subtitle, notice)
            try:
                return tp.run()
            except (KeyboardInterrupt, curses.error):
                return None
            finally:
                try:
                    stdscr.timeout(-1)
                    curses.endwin()
                except curses.error:
                    pass
        holder = {}

        def main(stdscr):
            tp = TextPrompt(stdscr, title, initial, subtitle, notice)
            holder["p"] = tp
            return tp.run()

        try:
            return curses.wrapper(main)
        except (KeyboardInterrupt, curses.error):
            return None

    @classmethod
    def _choose_shared(cls, stdscr, title, items, initial, query, allow_free, subtitle, notice,
                       show_filter=True, multi=False, preselected=None):
        """复用主界面窗口：步骤里已经 endwin 过，这里 reset 进来，结束再 endwin 回去。"""
        try:
            curses.reset_prog_mode()
            stdscr.clear()
            stdscr.refresh()
        except curses.error:
            pass
        p = Picker(stdscr, title, items, initial, query, allow_free, subtitle, notice,
                   show_filter, multi, preselected)
        result = None
        try:
            result = p.run()
        except (KeyboardInterrupt, curses.error):
            result = None
        finally:
            cls.last_query = p.query
            try:
                stdscr.timeout(-1)
                curses.endwin()
            except curses.error:
                pass
        return result

    @classmethod
    def _choose_standalone(cls, title, items, initial, query, allow_free, subtitle, notice,
                           show_filter=True, multi=False, preselected=None):
        """没有主界面时自己开一块屏幕（脚本/测试用）。"""
        holder = {}

        def main(stdscr):
            p = Picker(stdscr, title, items, initial, query, allow_free, subtitle, notice,
                       show_filter, multi, preselected)
            holder["p"] = p
            return p.run()

        try:
            result = curses.wrapper(main)
        except (KeyboardInterrupt, curses.error):
            result = None
        p = holder.get("p")
        cls.last_query = p.query if p is not None else query
        return result
