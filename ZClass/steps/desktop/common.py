"""桌面 / Shell 安装步骤。"""
import os
import re

from ...config import HOME
from ...model import CANCELLED
from ...picker import Picker
from ...shell import Shell
from ...status import Status
from ...taskview import TaskView

DMS_PACKAGE = "dux-shell"
DMS_EXTRA_PACKAGES = "matugen"
MANDARA_AUR_PKG = "mandara-bin"
NIRI_CONF = os.path.join(HOME, ".config/niri/config.kdl")
DMS_BINDS = os.path.join(HOME, ".config/niri/dms/binds.kdl")
ARCHINIT_BINDS = os.path.join(HOME, ".config/niri/archinit-binds.kdl")
ARCHINIT_BINDS_INCLUDE = 'include optional=true "archinit-binds.kdl"'


def _is_dms_line(line):
    s = line.strip()
    if not s or s.startswith("//"):
        return False
    return ('"dms/' in s or "'dms/" in s
            or (s.startswith("spawn-at-startup") and '"dms"' in s))


def _is_mandara_line(line):
    s = line.strip()
    if not s or s.startswith("//"):
        return False
    return ("mandara/generated" in s
            or (s.startswith("spawn-at-startup") and "mandara" in s))


def _is_noctalia_line(line):
    s = line.strip()
    if not s or s.startswith("//"):
        return False
    return s.startswith("spawn-at-startup") and "noctalia" in s


def _is_archinit_binds_line(line):
    s = line.strip()
    if not s or s.startswith("//"):
        return False
    return "archinit-binds.kdl" in s


def _strip_niri_lines(predicate):
    if not os.path.isfile(NIRI_CONF):
        return False
    text = Shell.read_file(NIRI_CONF)
    lines = text.splitlines()
    kept = [line for line in lines if not predicate(line)]
    if len(kept) == len(lines):
        return False
    Shell.write_file(NIRI_CONF, "\n".join(kept) + "\n")
    return True


def _disable_dms_niri():
    changed = _strip_niri_lines(_is_dms_line)
    systemd_user = os.path.join(HOME, ".config/systemd/user")
    if os.path.isdir(systemd_user):
        for name in os.listdir(systemd_user):
            if not name.endswith(".wants"):
                continue
            link = os.path.join(systemd_user, name, "dms.service")
            if os.path.lexists(link):
                try:
                    os.remove(link)
                    changed = True
                except OSError:
                    pass
    if changed:
        Shell.capture_all("systemctl --user daemon-reload 2>/dev/null || true")
    return changed


def _disable_mandara_niri():
    return _strip_niri_lines(_is_mandara_line)


def _disable_noctalia_niri():
    return _strip_niri_lines(_is_noctalia_line)


def _remove_shell_binds():
    changed = _strip_niri_lines(_is_archinit_binds_line)
    if os.path.exists(ARCHINIT_BINDS):
        try:
            os.remove(ARCHINIT_BINDS)
            changed = True
        except OSError:
            pass
    return changed


def _normalize_chord(token):
    """把 niri 键位规范成可比较的形式（忽略修饰键顺序与常见别名）。"""
    parts = [p.strip() for p in token.split("+")]
    if not parts or not parts[-1]:
        return ""
    key = parts[-1].lower()
    key = {"esc": "escape", "enter": "return"}.get(key) or key
    aliases = {
        "mod": "super", "super": "super", "win": "super",
        "mod4": "super", "logo": "super",
        "ctrl": "ctrl", "control": "ctrl",
        "alt": "alt", "mod1": "alt",
        "shift": "shift", "hyper": "hyper", "mod3": "hyper",
        "mod5": "mod5", "altgr": "mod5", "iso_level3_shift": "mod5",
    }
    mods = set()
    for part in parts[:-1]:
        if part:
            mods.add(aliases.get(part.lower()) or part.lower())
    order = ("super", "ctrl", "alt", "shift", "hyper", "mod5")
    ordered = [m for m in order if m in mods] + sorted(mods - set(order))
    return "+".join(ordered + [key])


def _bind_chord_from_line(line):
    s = line.strip()
    if not s or s.startswith(("//", "/-")):
        return ""
    token = s.split()[0]
    if "+" not in token and not token.startswith("XF86") and token != "Print":
        return ""
    if token[0] in "\"'/." or "=" in token:
        return ""
    return _normalize_chord(token)


def _niri_include_target(path, line):
    s = line.strip()
    if not s.startswith("include") or s.startswith(("//", "/-")):
        return None
    if not re.match(r"^include\s", s):
        return None
    quoted = re.findall(r'"([^"]*)"', s)
    if not quoted:
        return None
    target = os.path.expanduser(quoted[-1])
    if not os.path.isabs(target):
        target = os.path.join(os.path.dirname(path), target)
    return os.path.normpath(target)


def _read_bind_body(lines, start):
    """从 bind 头部行开始读取其 { ... } 内容，返回 (body, next_index)。"""
    first = lines[start]
    body_parts = []
    if "{" not in first:
        return "", start + 1
    after = first.split("{", 1)[1]
    if "}" in after:
        return after.split("}", 1)[0].strip(), start + 1
    if after.strip():
        body_parts.append(after)
    i = start + 1
    while i < len(lines) and "}" not in lines[i]:
        body_parts.append(lines[i])
        i += 1
    if i < len(lines):
        body_parts.append(lines[i].split("}", 1)[0])
        i += 1
    return " ".join(body_parts).strip(), i


def _existing_niri_binds():
    """按 niri 的 include 顺序收集现有键位及其最后一个动作体。"""
    bodies = {}
    seen = set()
    archinit_real = os.path.realpath(ARCHINIT_BINDS)

    def visit(path):
        real = os.path.realpath(path)
        if real in seen or real == archinit_real:
            return
        seen.add(real)
        if not os.path.isfile(path):
            return
        lines = Shell.read_file(path).splitlines()
        i = 0
        while i < len(lines):
            target = _niri_include_target(path, lines[i])
            if target:
                visit(target)
                i += 1
                continue
            chord = _bind_chord_from_line(lines[i])
            if not chord:
                i += 1
                continue
            body, i = _read_bind_body(lines, i)
            bodies[chord] = body

    if os.path.isfile(NIRI_CONF):
        visit(NIRI_CONF)
    return bodies


_TERMINAL_NAMES = (
    "kitty", "ghostty", "alacritty", "foot", "wezterm",
    "konsole", "gnome-terminal", "xfce4-terminal", "xterm",
)


def _spawn_command(text):
    m = re.search(r'spawn(?:-sh)?\s+"([^"]+)"', text or "")
    return m.group(1) if m else ""


def _is_uninstalled_terminal_bind(body):
    """现有键位是否在执行一个本机未安装的终端（如 niri 默认的 alacritty）。"""
    cmd = _spawn_command(body)
    if not cmd or cmd.rsplit("/", 1)[-1] not in _TERMINAL_NAMES:
        return False
    return not Shell.which(cmd)


def _target_is_installed_terminal(target):
    cmd = _spawn_command(target)
    if not cmd or cmd.rsplit("/", 1)[-1] not in _TERMINAL_NAMES:
        return False
    return Shell.which(cmd)


def _parse_dms_binds():
    if not os.path.isfile(DMS_BINDS):
        return None
    text = Shell.read_file(DMS_BINDS)
    result = []
    in_binds = False
    header = None
    body_parts = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("//"):
            continue
        if not in_binds:
            if line.startswith("binds") and "{" in line:
                in_binds = True
            continue
        if header is None:
            if "{" not in line:
                if line == "}":
                    break
                continue
            before, after = line.split("{", 1)
            header = before.strip()
            after = after.strip()
            if "}" in after:
                body = after.split("}", 1)[0].strip()
                if header and body:
                    result.append((header, body))
                header = None
                body_parts = []
            else:
                body_parts = [after] if after else []
        else:
            if "}" in line:
                before = line.split("}", 1)[0].strip()
                if before:
                    body_parts.append(before)
                body = " ".join(body_parts).strip()
                if header and body:
                    result.append((header, body))
                header = None
                body_parts = []
            else:
                body_parts.append(line)
    return result


def _dms_bind_target(shell, header, body):
    quoted = re.findall(r'"([^"]*)"', body)
    action = ""
    if quoted[:3] == ["dms", "ipc", "call"]:
        args = tuple(quoted[3:])
        actions = {
            ("spotlight", "toggle"): "launcher",
            ("clipboard", "toggle"): "clipboard",
            ("control-center", "toggle"): "control_center",
            ("dash", "toggle", "media"): "media",
            ("powermenu", "toggle"): "power_menu",
            ("dash", "toggle", "wallpaper"): "wallpaper",
            ("settings", "focusOrToggle"): "settings",
            ("lock", "lock"): "lock",
            ("color-picker", "toggle"): "color_picker",
            ("night", "toggle"): "night_mode",
            ("inhibit", "toggle"): "inhibit",
            ("audio", "increment", "3"): "volume_up",
            ("audio", "decrement", "3"): "volume_down",
            ("audio", "mute"): "volume_mute",
            ("audio", "micmute"): "mic_mute",
            ("mpris", "playPause"): "media_toggle",
            ("mpris", "previous"): "media_prev",
            ("mpris", "next"): "media_next",
            ("mpris", "increment", "3"): "media_volume_up",
            ("mpris", "decrement", "3"): "media_volume_down",
            ("brightness", "increment", "5", ""): "brightness_up",
            ("brightness", "decrement", "5", ""): "brightness_down",
            ("keybinds", "toggle", "niri"): "keybinds",
            ("notifications", "toggle"): "notifications",
        }
        action = actions.get(args, "")
        if not action:
            return None
    elif quoted[:2] == ["dms", "screenshot"]:
        mode = quoted[2] if len(quoted) > 2 else "region"
        action = {
            "full": "screenshot_full",
            "window": "screenshot_window",
        }.get(mode, "screenshot_region")
    elif "dms" in body:
        return None
    else:
        terminal = _preferred_terminal()
        if terminal:
            body = re.sub(
                r'(spawn(?:-sh)?\s+)"(?:kitty|ghostty|alacritty)"',
                lambda m: f'{m.group(1)}"{terminal}"', body)
        return body

    mapping = {
        "noctalia": {
            "launcher": 'spawn-sh "noctalia msg panel-toggle launcher"',
            "clipboard": 'spawn-sh "noctalia msg panel-toggle clipboard"',
            "control_center": 'spawn-sh "noctalia msg panel-toggle control-center"',
            "media": 'spawn-sh "noctalia msg panel-toggle control-center media"',
            "power_menu": 'spawn-sh "noctalia msg panel-toggle session"',
            "wallpaper": 'spawn-sh "noctalia msg panel-toggle wallpaper"',
            "settings": 'spawn-sh "noctalia msg settings-toggle"',
            "lock": 'spawn-sh "noctalia msg session lock"',
            "color_picker": 'spawn-sh "noctalia msg color-pick"',
            "night_mode": 'spawn-sh "noctalia msg nightlight-toggle"',
            "inhibit": 'spawn-sh "noctalia msg caffeine-toggle"',
            "volume_up": 'spawn-sh "noctalia msg volume-up"',
            "volume_down": 'spawn-sh "noctalia msg volume-down"',
            "volume_mute": 'spawn-sh "noctalia msg volume-mute"',
            "mic_mute": 'spawn-sh "noctalia msg mic-mute"',
            "media_toggle": 'spawn-sh "noctalia msg media toggle"',
            "media_prev": 'spawn-sh "noctalia msg media previous"',
            "media_next": 'spawn-sh "noctalia msg media next"',
            "media_volume_up": 'spawn-sh "noctalia msg media volume-up"',
            "media_volume_down": 'spawn-sh "noctalia msg media volume-down"',
            "brightness_up": 'spawn-sh "noctalia msg brightness-up"',
            "brightness_down": 'spawn-sh "noctalia msg brightness-down"',
            "screenshot_region": 'spawn-sh "noctalia msg screenshot-region"',
            "screenshot_full": 'spawn-sh "noctalia msg screenshot-fullscreen"',
            "screenshot_window": 'spawn-sh "noctalia msg screenshot-window"',
        },
        "mandara": {
            "launcher": 'spawn "mandara" "msg" "launcher" "toggle"',
            "media": 'spawn "mandara" "msg" "panel" "open" "media"',
            "power_menu": 'spawn "mandara" "msg" "session" "menu"',
            "wallpaper": 'spawn "mandara" "msg" "wallpaper" "picker" "toggle"',
            "settings": 'spawn "mandara" "studio"',
            "lock": 'spawn "mandara" "msg" "lock"',
            "color_picker": 'spawn "mandara" "msg" "color-picker" "pick"',
            "night_mode": 'spawn "mandara" "msg" "nightlight" "toggle"',
            "volume_up": 'spawn "mandara" "msg" "audio" "volume" "up"',
            "volume_down": 'spawn "mandara" "msg" "audio" "volume" "down"',
            "volume_mute": 'spawn "mandara" "msg" "audio" "mute"',
            "mic_mute": 'spawn "mandara" "msg" "audio" "mic" "mute"',
            "brightness_up": 'spawn "mandara" "msg" "brightness" "up" "10"',
            "brightness_down": 'spawn "mandara" "msg" "brightness" "down" "10"',
            "screenshot_region": 'spawn "mandara" "msg" "screenshot" "region"',
            "screenshot_full": 'spawn "mandara" "msg" "screenshot" "screen"',
            "screenshot_window": 'spawn "mandara" "msg" "screenshot" "window"',
            "keybinds": 'spawn "mandara" "msg" "keybinds" "toggle"',
            "notifications": 'spawn "mandara" "msg" "sidebar" "tab" "open" "notifications"',
        },
    }
    return mapping.get(shell, {}).get(action)


def _write_shell_binds(shell):
    parsed = _parse_dms_binds()
    existing = _existing_niri_binds()
    lines = []
    used = set()
    mode = ""
    if parsed:
        for header, body in parsed:
            chord = _bind_chord_from_line(header)
            target = _dms_bind_target(shell, header, body)
            if not target:
                continue
            target = target.strip()
            if not target.endswith(";"):
                target += ";"
            override_stale = (
                chord in existing
                and _is_uninstalled_terminal_bind(existing[chord])
                and _target_is_installed_terminal(target)
            )
            if chord and (chord in used or (chord in existing and not override_stale)):
                continue
            if chord:
                used.add(chord)
            lines.append(f"    {header} {{ {target} }}")
        mode = "dms"
    else:
        terminal = _preferred_terminal()
        if terminal:
            for header in (
                'Mod+T hotkey-overlay-title="Open Terminal"',
                'Mod+Return hotkey-overlay-title="Open Terminal"',
            ):
                chord = _bind_chord_from_line(header)
                if chord in used:
                    continue
                if chord in existing and not _is_uninstalled_terminal_bind(existing[chord]):
                    continue
                used.add(chord)
                lines.append(f'    {header} {{ spawn "{terminal}"; }}')
            if lines:
                mode = "terminal"
    if not lines:
        _remove_shell_binds()
        return ""
    content = (
        f"// Managed by ArchInit — shortcuts for {shell}\n"
        "binds {\n" + "\n".join(lines) + "\n}\n")
    os.makedirs(os.path.dirname(ARCHINIT_BINDS), exist_ok=True)
    Shell.write_file(ARCHINIT_BINDS, content)
    _ensure_niri_line(ARCHINIT_BINDS_INCLUDE)
    return mode


def _ensure_niri_line(line):
    os.makedirs(os.path.dirname(NIRI_CONF), exist_ok=True)
    text = Shell.read_file(NIRI_CONF)
    if any(existing.strip() == line for existing in text.splitlines()):
        return False
    prefix = "\n" if text and not text.endswith("\n") else ""
    Shell.write_file(NIRI_CONF, f"{prefix}{line}\n", append=True)
    return True


def _detect_compositor():
    return next(
        (name for cmd, name in (("niri", "niri"), ("Hyprland", "hyprland"),
                                ("mango", "mango")) if Shell.which(cmd)),
        "")


def _preferred_terminal():
    return next(
        (name for name in ("kitty", "ghostty", "alacritty")
         if Shell.which(name)),
        "")


def _detect_mandara_compositor():
    for cmd, name in (("niri", "niri"), ("Hyprland", "hyprland"),
                      ("mango", "mango"), ("sway", "sway"),
                      ("labwc", "labwc"), ("kwin_wayland", "kwin"),
                      ("river", "river"), ("cosmic-comp", "cosmic"),
                      ("umbriel", "umbriel"), ("aqueous", "aqueous"),
                      ("driftwm", "driftwm")):
        if Shell.which(cmd):
            return name
    return ""
