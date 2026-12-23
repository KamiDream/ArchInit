"""分类：桌面安装 / Desktop Install、Shell 安装 / Shell Install。

桌面安装按“直接输出到终端”的方式执行（不使用任务面板），
命令的进度与输出都留在终端上，方便确认安装过程。
"""
import os

from ..config import HOME
from ..shell import Shell
from ..status import Status
from ..style import Style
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
        print(f">>> Installing Dux Shell (DMS) via package manager: {DMS_PACKAGE}")
        if Shell.ok(f"pacman -Si {DMS_PACKAGE} >/dev/null 2>&1"):
            pkgs = f"{DMS_PACKAGE} {DMS_EXTRA_PACKAGES}"
            print(f"    pacman -S --needed --noconfirm {pkgs}")
            ok, out = Shell.pacman(pkgs)
        elif Shell.which("yay"):
            pkgs = f"dux-shell-git {DMS_EXTRA_PACKAGES}"
            print(f"    dux-shell not found in repos; trying AUR via yay: {pkgs}...")
            ok, out = Shell.quiet_user(f"yay -S --needed --noconfirm {pkgs}")
        else:
            print(Style.yellow(
                f"    ⚠️  仓库中未找到 {DMS_PACKAGE}，且未安装 yay / "
                f"{DMS_PACKAGE} not found in repos and yay is unavailable"))
            return False
        if out:
            print(out)
        if not ok:
            print(Style.yellow("    ⚠️  Dux Shell 安装失败 / installation failed"))
            return False
        if _disable_mandara_niri():
            print("    已从 niri 配置移除 Mandara 项 / removed Mandara integration from niri config")
        print("    ✅ Dux Shell 已安装 / installed")
        compositor = next(
            (name for cmd, name in (("niri", "niri"), ("Hyprland", "hyprland"),
                                    ("mango", "mango")) if Shell.which(cmd)),
            "")
        if not compositor:
            print(Style.yellow(
                "    ⚠️  未检测到受支持的合成器（niri / Hyprland / mango），已跳过 `dms setup`；"
                "安装合成器后可手动运行 `dms setup` / "
                "skipped dms setup — install a supported compositor first, then run `dms setup`"))
            return True
        terminal = next(
            (t for t in ("kitty", "ghostty", "alacritty") if Shell.which(t)), "")
        niri_conf = NIRI_CONF
        setup_cmd = f"dms setup headless --compositor {compositor} --skip-existing"
        if compositor == "niri" and os.path.isfile(niri_conf):
            existing = Shell.read_file(niri_conf)
            if '"dms/' not in existing and "'dms/" not in existing:
                print("    现有 niri 配置未引入 DMS，将备份后重新部署 / "
                      "existing niri config has no DMS includes; redeploying with backup")
                setup_cmd = "dms setup headless --compositor niri --force"
        if setup_cmd.endswith("--skip-existing") and terminal:
            setup_cmd += f" --terminal {terminal}"
        print(f">>> Running `{setup_cmd}` ...")
        setup_ok = Shell.run_in_tty(setup_cmd)
        if not setup_ok:
            print(Style.yellow(
                "    ⚠️  `dms setup headless` 未完成；可稍后手动运行 `dms setup` / "
                "setup did not finish — run `dms setup` manually later"))
            return False
        if compositor == "niri":
            conf = Shell.read_file(niri_conf)
            wants = os.path.join(
                HOME, ".config/systemd/user/niri.service.wants/dms.service")
            if 'spawn-at-startup "dms"' not in conf and not os.path.lexists(wants):
                print("    补充 niri 启动项：systemctl --user add-wants niri.service dms / "
                      "adding niri autostart")
                Shell.capture_all("systemctl --user add-wants niri.service dms 2>/dev/null")
            if 'spawn-at-startup "dms"' not in conf and not os.path.lexists(wants):
                print("    无法添加 systemd wants，回退到 spawn-at-startup / "
                      "falling back to spawn-at-startup")
                Shell.write_file(niri_conf,
                                 '\nspawn-at-startup "dms" "run"\n', append=True)
                conf = Shell.read_file(niri_conf)
            if 'spawn-at-startup "dms"' not in conf and not os.path.lexists(wants):
                print(Style.yellow(
                    "    ⚠️  未找到 DMS 随 niri 启动的配置（systemd wants 或 spawn-at-startup）；"
                    "请检查 `systemctl --user status dms.service` / "
                    "DMS autostart entry not found — check dms.service"))
                return False
        print("    ✅ Dux Shell 已安装并完成 `dms setup headless`；重新登录后切换到 Dux Shell / "
              "installed and configured — log out and back in to switch to Dux Shell")
        return True

    @staticmethod
    def install_mandara():
        if not Shell.which("yay"):
            print(Style.yellow(
                "    ⚠️  需要先安装 yay（基础初始化 → AUR 助手）/ "
                "yay is required — install it via Basic Initialization → AUR Helper first"))
            return False
        print(f">>> Installing Mandara Shell ({MANDARA_AUR_PKG}) via yay...")
        ok, out = Shell.quiet_user(f"yay -S --needed --noconfirm {MANDARA_AUR_PKG}")
        if out:
            print(out)
        if not ok:
            print(Style.yellow("    ⚠️  Mandara Shell 安装失败 / installation failed"))
            return False
        if not Shell.which("mandara"):
            print(Style.yellow("    ⚠️  未找到 mandara 命令，安装可能未完成 / mandara command not found"))
            return False
        if _disable_dms_niri():
            print("    已从 niri 配置/自启动移除 DMS 项 / removed DMS integration and autostart")
        print("    ✅ Mandara Shell 已安装 / installed")
        print(">>> Running `mandara setup` (interactive setup)...")
        setup_ok = Shell.run_in_tty("mandara setup")
        if not setup_ok:
            print(Style.yellow(
                "    ⚠️  `mandara setup` 未完成；可稍后手动运行 `mandara setup` / "
                "setup did not finish — run `mandara setup` manually later"))
            return False
        if Shell.which("niri"):
            conf = Shell.read_file(NIRI_CONF)
            if "mandara/generated" not in conf:
                print(Style.yellow(
                    "    ⚠️  niri 配置中未找到 Mandara include；请检查 `mandara setup` / "
                    "Mandara include not found in niri config"))
                return False
        print("    ✅ Mandara Shell 已安装并完成 `mandara setup`；重新登录后切换到 Mandara Shell / "
              "installed and configured — log out and back in to switch to Mandara Shell")
        return True
