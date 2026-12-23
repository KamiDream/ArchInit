"""分类：桌面安装 / Desktop Install、Shell 安装 / Shell Install。

桌面安装按“直接输出到终端”的方式执行（不使用任务面板），
命令的进度与输出都留在终端上，方便确认安装过程。
"""
import os

from ..config import HOME
from ..shell import Shell
from ..status import Status
from ..taskview import TaskView

DMS_PACKAGE = "dux-shell"
DMS_EXTRA_PACKAGES = "matugen"
MANDARA_AUR_PKG = "mandara-bin"
NIRI_CONF = os.path.join(HOME, ".config/niri/config.kdl")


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


class DesktopSteps:
    @classmethod
    def core(cls):
        def hide_nautilus():
            """把 xdg-desktop-portal-gnome 依赖带进来的 Nautilus 从启动菜单隐藏。

            nautilus 是 xdg-desktop-portal-gnome 的硬依赖，不能卸载；
            在用户级 applications 目录写同名 .desktop 覆盖 NoDisplay=true。
            """
            path = os.path.join(HOME, ".local/share/applications/org.gnome.Nautilus.desktop")
            os.makedirs(os.path.dirname(path), exist_ok=True)
            Shell.write_file(path,
                             "[Desktop Entry]\n"
                             "Type=Application\n"
                             "Name=Files\n"
                             "NoDisplay=true\n")
            return True

        ok = TaskView.run("桌面安装 · niri 核心组件 / Core Components", [
            ("安装 niri 合成器 / install niri",
             lambda: Shell.pacman("niri")),
            ("安装 kimageformats / power-profiles-daemon / cava",
             lambda: Shell.pacman("kimageformats power-profiles-daemon cava")),
            ("安装 xdg-desktop-portal-gnome",
             lambda: Shell.pacman("xdg-desktop-portal-gnome")),
            ("隐藏启动菜单里的 Nautilus / hide Nautilus from launcher", hide_nautilus),
            ("安装密钥库 / gnome-keyring / libsecret / seahorse",
             lambda: Shell.pacman("gnome-keyring libsecret seahorse")),
        ])
        Status.set("✅ niri 核心组件已安装（密钥库重新登录后自动启动）/ installed" if ok
                   else "❌ core 组件安装失败 / install failed")
        return ok

    @staticmethod
    def register_dms():
        state = {"compositor": ""}

        def install_packages():
            if Shell.ok(f"pacman -Si {DMS_PACKAGE} >/dev/null 2>&1"):
                pkgs = f"{DMS_PACKAGE} {DMS_EXTRA_PACKAGES}"
                ok, out = Shell.pacman(pkgs)
            elif Shell.which("yay"):
                pkgs = f"dux-shell-git {DMS_EXTRA_PACKAGES}"
                ok, out = Shell.quiet_user(f"yay -S --needed --noconfirm {pkgs}")
            else:
                return False, (f"{DMS_PACKAGE} not found in repos and yay is unavailable")
            if not ok:
                return False, Shell.brief(out) or "package installation failed"
            return True

        def disable_mandara():
            _disable_mandara_niri()
            _disable_noctalia_niri()
            return True

        def deploy_setup():
            compositor = _detect_compositor()
            if not compositor:
                return True
            terminal = next(
                (t for t in ("kitty", "ghostty", "alacritty") if Shell.which(t)), "")
            setup_cmd = f"dms setup headless --compositor {compositor} --skip-existing"
            if compositor == "niri" and os.path.isfile(NIRI_CONF):
                existing = Shell.read_file(NIRI_CONF)
                if '"dms/' not in existing and "'dms/" not in existing:
                    setup_cmd = "dms setup headless --compositor niri --force"
            if setup_cmd.endswith("--skip-existing") and terminal:
                setup_cmd += f" --terminal {terminal}"
            ok, out = Shell.quiet(setup_cmd)
            if not ok:
                return False, Shell.brief(out) or "dms setup headless failed"
            state["compositor"] = compositor
            return True

        def verify_autostart():
            if state["compositor"] != "niri":
                return True
            conf = Shell.read_file(NIRI_CONF)
            wants = os.path.join(
                HOME, ".config/systemd/user/niri.service.wants/dms.service")
            if 'spawn-at-startup "dms"' not in conf and not os.path.lexists(wants):
                Shell.capture_all("systemctl --user add-wants niri.service dms 2>/dev/null")
                Shell.capture_all("systemctl --user daemon-reload 2>/dev/null || true")
            if 'spawn-at-startup "dms"' not in conf and not os.path.lexists(wants):
                Shell.write_file(NIRI_CONF,
                                 '\nspawn-at-startup "dms" "run"\n', append=True)
                conf = Shell.read_file(NIRI_CONF)
            if 'spawn-at-startup "dms"' not in conf and not os.path.lexists(wants):
                return False, "DMS autostart entry not found"
            return True

        ok = TaskView.run("Shell 安装 · Dux Shell / Dux Shell", [
            ("安装 Dux Shell + matugen / install packages", install_packages),
            ("禁用 Mandara/Noctalia 的 niri 集成 / disable other shells", disable_mandara),
            ("执行 dms setup headless / deploy configs", deploy_setup),
            ("校验 niri 自启动 / verify autostart", verify_autostart),
        ])
        if ok:
            if state["compositor"]:
                Status.set("✅ Dux Shell 已安装并配置，重新登录后切换生效 / "
                           "installed and configured — re-login to switch")
            else:
                Status.set("✅ Dux Shell 已安装（未检测到合成器，已跳过 dms setup）/ "
                           "installed; compositor not found, setup skipped")
        else:
            Status.set("❌ Dux Shell 安装/配置失败 / failed")
        return ok

    @staticmethod
    def install_mandara():
        def check_yay():
            if not Shell.which("yay"):
                return False, ("需要先安装 yay（基础初始化 → AUR 助手）/ "
                               "yay is required — install it via AUR Helper first")
            return True

        def install_package():
            ok, out = Shell.quiet_user(f"yay -S --needed --noconfirm {MANDARA_AUR_PKG}")
            if not ok:
                return False, Shell.brief(out) or "yay installation failed"
            return True

        def disable_dms():
            _disable_dms_niri()
            _disable_noctalia_niri()
            return True

        def run_setup():
            if not Shell.which("mandara"):
                return False, "mandara command not found"
            compositor = _detect_mandara_compositor()
            cmd = "mandara setup --autostart"
            if compositor:
                cmd = f"mandara setup --compositor {compositor} --autostart"
            ok, out = Shell.quiet(cmd)
            if not ok:
                return False, Shell.brief(out) or "mandara setup failed"
            if compositor == "niri":
                conf = Shell.read_file(NIRI_CONF)
                if "mandara/generated" not in conf:
                    return False, "Mandara include not found in niri config"
            return True

        ok = TaskView.run("Shell 安装 · Mandara Shell / Mandara Shell", [
            ("检查 yay / check yay", check_yay),
            ("安装 mandara-bin / install package", install_package),
            ("禁用 DMS/Noctalia 的 niri 集成和自启动 / disable other shells", disable_dms),
            ("执行 mandara setup --autostart / run setup", run_setup),
        ])
        if ok:
            Status.set("✅ Mandara Shell 已安装并配置，重新登录后切换生效 / "
                       "installed and configured — re-login to switch")
        else:
            Status.set("❌ Mandara Shell 安装/配置失败 / failed")
        return ok

    @staticmethod
    def install_noctalia():
        def install_packages():
            ok, out = Shell.pacman("noctalia")
            if not ok:
                return False, Shell.brief(out) or "package installation failed"
            return True

        def disable_other_shells():
            _disable_dms_niri()
            _disable_mandara_niri()
            return True

        def enable_autostart():
            if not Shell.which("noctalia"):
                return False, "noctalia command not found"
            _ensure_niri_line('spawn-at-startup "noctalia"')
            conf = Shell.read_file(NIRI_CONF)
            if 'spawn-at-startup "noctalia"' not in conf:
                return False, "noctalia autostart entry not found in niri config"
            return True

        ok = TaskView.run("Shell 安装 · Noctalia Shell / Noctalia Shell", [
            ("安装 noctalia / install noctalia", install_packages),
            ("禁用 DMS/Mandara 的 niri 集成 / disable other shells", disable_other_shells),
            ("配置 niri 自启动 / configure autostart", enable_autostart),
        ])
        if ok:
            Status.set("✅ Noctalia Shell 已安装并配置，重新登录后切换生效 / "
                       "installed and configured — re-login to switch")
        else:
            Status.set("❌ Noctalia Shell 安装/配置失败 / failed")
        return ok
