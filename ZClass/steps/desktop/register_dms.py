"""桌面 / Shell 安装步骤。"""
import os
import re

from ...config import HOME
from ...model import CANCELLED
from ...picker import Picker
from ...shell import Shell
from ...status import Status
from ...taskview import TaskView


from .common import DMS_PACKAGE, DMS_EXTRA_PACKAGES, MANDARA_AUR_PKG, NIRI_CONF, DMS_BINDS, ARCHINIT_BINDS, ARCHINIT_BINDS_INCLUDE, _is_dms_line, _is_mandara_line, _is_noctalia_line, _is_archinit_binds_line, _strip_niri_lines, _disable_dms_niri, _disable_mandara_niri, _disable_noctalia_niri, _remove_shell_binds, _normalize_chord, _bind_chord_from_line, _niri_include_target, _read_bind_body, _existing_niri_binds, _TERMINAL_NAMES, _spawn_command, _is_uninstalled_terminal_bind, _target_is_installed_terminal, _parse_dms_binds, _dms_bind_target, _write_shell_binds, _ensure_niri_line, _detect_compositor, _preferred_terminal, _detect_mandara_compositor

def run():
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
        _remove_shell_binds()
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
