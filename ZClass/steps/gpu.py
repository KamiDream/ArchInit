"""分类：显卡驱动安装 / GPU Drivers。"""
import re

from ..model import CANCELLED
from ..picker import Picker
from ..shell import Shell
from ..status import Status
from ..taskview import TaskView

_NVIDIA_OPEN_RE = re.compile(
    r"\b(?:TU|GA|AD|GB|GH)\d{3}\b"
    r"|\b(?:GTX\s*16\d0|RTX\s*(?:20|30|40|50)\d0|RTX\s*A\d+|TITAN\s*RTX)\b",
    re.IGNORECASE)
_NVIDIA_580_RE = re.compile(
    r"\b(?:GM|GP|GV)\d{3}\b"
    r"|\b(?:GTX\s*(?:9|10)\d0|TITAN\s*V|MX\s*(?:150|230|250|330|350))\b",
    re.IGNORECASE)


class GpuSteps:
    @classmethod
    def nvidia(cls):
        headers = []

        def detect_nvidia_gpu():
            """通过 lspci 检测 NVIDIA 显卡，返回 (名称列表, 是否 Turing+, 是否 580xx 支持)。"""
            if not Shell.which("lspci"):
                return [], False, False
            out = Shell.capture("lspci -nn 2>/dev/null")
            lines = []
            for line in out.splitlines():
                if "10de:" not in line and "NVIDIA" not in line:
                    continue
                if re.search(r"(VGA compatible controller|3D controller|Display controller)",
                             line, re.IGNORECASE):
                    lines.append(line)
            names = []
            for line in lines:
                desc = line.split(": ", 1)[-1]
                desc = desc.replace("NVIDIA Corporation ", "")
                names.append(desc.strip())
            text = "\n".join(lines)
            return (names, bool(_NVIDIA_OPEN_RE.search(text)),
                    bool(_NVIDIA_580_RE.search(text)))

        def detect():
            if Shell.installed("linux"):
                headers.append("linux-headers")
            if Shell.installed("linux-zen"):
                headers.append("linux-zen-headers")
            if not headers:
                return False, "未检测到 linux/linux-zen 内核 / no supported kernel"
            return True

        def install_headers():
            return Shell.pacman(" ".join(headers))

        names, open_supported, legacy580_supported = detect_nvidia_gpu()
        if not open_supported:
            if names:
                if legacy580_supported:
                    tip = ("需要手动安装版本化驱动（如 nvidia-580xx-dkms + nvidia-580xx-utils）/ "
                           "install versioned packages manually (e.g. nvidia-580xx-dkms + nvidia-580xx-utils)")
                else:
                    tip = ("可能是 Kepler 及更早显卡，需手动安装 470xx 等更老版本化驱动 / "
                           "may be Kepler or older; install an older legacy branch (e.g. 470xx) manually")
                subtitle = f"检测到旧显卡 / Legacy NVIDIA GPU: {'; '.join(names)} · {tip}"
            else:
                subtitle = ("未检测到 NVIDIA 显卡；本步骤只自动处理 Turing 及更新显卡 / "
                            "no NVIDIA GPU detected; this step only handles Turing and newer")
            Picker.choose(
                "旧显卡不处理 / Legacy NVIDIA GPU",
                [("返回（仅提示，不安装）/ Back (notice only)", "")],
                initial=0, subtitle=subtitle,
                notice="⚠️ 旧卡只提示，不自动安装驱动 / legacy GPUs are notice-only")
            return CANCELLED

        subtitle = (f"检测到显卡 / Detected: {'; '.join(names)}"
                    f" · 推荐 / Recommended: nvidia-open-dkms")
        rows = [
            ("安装 nvidia-open-dkms / Install",
             "官方源 · Turing（GTX 1650）及更新 / official repo"),
            ("跳过 / Skip", "不安装驱动 / do not install"),
        ]
        idx = Picker.choose(
            "安装 NVIDIA 驱动 / Install NVIDIA Driver", rows,
            initial=0, subtitle=subtitle)
        if not isinstance(idx, int) or idx == 1:
            return CANCELLED

        driver_name = "nvidia-open-dkms"
        task_label = "安装 nvidia-open-dkms / utils / settings"

        def install_driver():
            conflicts = ("nvidia-dkms", "nvidia", "nvidia-open",
                         "nvidia-580xx-dkms", "nvidia-580xx-utils",
                         "nvidia-580xx-settings")
            to_remove = [p for p in conflicts if Shell.installed(p)]
            if to_remove:
                ok, out = Shell.pacman(" ".join(to_remove), "-Rns --noconfirm")
                if not ok:
                    return False, Shell.brief(out)
            return Shell.pacman("nvidia-open-dkms nvidia-utils nvidia-settings")

        def set_modules():
            cmd = "sed -i 's/^MODULES=()/MODULES=(nvidia nvidia_modeset nvidia_uvm nvidia_drm)/' /etc/mkinitcpio.conf"
            ok1, out1 = Shell.sudo(cmd)
            ok2, out2 = Shell.sudo(
                "sed -i 's/^#MODULES=()/MODULES=(nvidia nvidia_modeset nvidia_uvm nvidia_drm)/' "
                "/etc/mkinitcpio.conf")
            return (ok1 and ok2), Shell.brief(out1 + out2)

        def drop_kms():
            hooks = Shell.capture("grep '^HOOKS=' /etc/mkinitcpio.conf")
            if not hooks or "kms" not in hooks:
                return True
            return Shell.sudo("sed -i '/^HOOKS=/ s/ *kms *//' /etc/mkinitcpio.conf")

        ok = TaskView.run("显卡驱动 · NVIDIA / NVIDIA Graphics Driver", [
            ("检测已安装内核 / detect kernels", detect),
            ("安装内核头文件 / install kernel headers", install_headers),
            (task_label, install_driver),
            ("写入 MODULES=(nvidia …)", set_modules),
            ("从 HOOKS 移除 kms / drop kms", drop_kms),
            ("重新生成 initramfs / mkinitcpio -P", lambda: Shell.sudo("mkinitcpio -P")),
        ])
        Status.set(f"✅ NVIDIA 驱动（{driver_name}）已安装，重启后生效 / installed — reboot to apply" if ok
                   else "❌ NVIDIA 驱动安装失败 / install failed")
        return ok

    @classmethod
    def intel(cls):
        ok = TaskView.run("显卡驱动 · Intel 核显 / Intel Integrated Graphics", [
            ("安装 mesa / vulkan-intel / intel-media-driver / mesa-utils",
             lambda: Shell.pacman("mesa vulkan-intel intel-media-driver mesa-utils")),
        ])
        Status.set("✅ Intel 核显驱动已就绪（已装的包自动跳过）/ ready — installed packages skipped" if ok
                   else "❌ Intel 核显驱动安装失败 / install failed")
        return ok

    @classmethod
    def amd(cls):
        ok = TaskView.run("显卡驱动 · AMD 核显 / AMD Integrated Graphics", [
            ("安装 mesa / vulkan-radeon / libva-mesa-driver / mesa-utils",
             lambda: Shell.pacman("mesa vulkan-radeon libva-mesa-driver mesa-utils")),
        ])
        Status.set("✅ AMD 核显驱动已就绪（已装的包自动跳过）/ ready — installed packages skipped" if ok
                   else "❌ AMD 核显驱动安装失败 / install failed")
        return ok
