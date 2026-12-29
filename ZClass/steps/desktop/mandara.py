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

    state = {"shortcuts": ""}

    def disable_dms():
        _disable_dms_niri()
        _disable_noctalia_niri()
        _remove_shell_binds()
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

    def apply_dms_shortcuts():
        state["shortcuts"] = _write_shell_binds("mandara")
        return True

    ok = TaskView.run("Shell 安装 · Mandara Shell / Mandara Shell", [
        ("检查 yay / check yay", check_yay),
        ("安装 mandara-bin / install package", install_package),
        ("禁用 DMS/Noctalia 的 niri 集成和自启动 / disable other shells", disable_dms),
        ("执行 mandara setup --autostart / run setup", run_setup),
        ("配置快捷键（沿用 DMS / 终端兜底）/ configure shortcuts", apply_dms_shortcuts),
    ])
    if ok:
        if state["shortcuts"] == "dms":
            note = "已沿用 DMS 快捷键"
        elif state["shortcuts"] == "terminal":
            note = "已配置终端快捷键（未检测到 DMS 配置）"
        else:
            note = "未检测到 DMS 快捷键配置，保留默认快捷键"
        Status.set(f"✅ Mandara Shell 已安装并配置（{note}），重新登录后切换生效 / "
                   f"installed and configured — re-login to switch")
    else:
        Status.set("❌ Mandara Shell 安装/配置失败 / failed")
    return ok
