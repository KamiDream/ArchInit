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
_KERNEL_HEADERS = {
    "linux": "linux-headers",
    "linux-lts": "linux-lts-headers",
    "linux-zen": "linux-zen-headers",
    "linux-hardened": "linux-hardened-headers",
    "linux-rt": "linux-rt-headers",
    "linux-rt-lts": "linux-rt-lts-headers",
}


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
            installed = set(Shell.capture("pacman -Qq 2>/dev/null").split())
            headers.extend(h for pkg, h in _KERNEL_HEADERS.items() if pkg in installed)
            if not headers:
                return False, ("未检测到受支持的内核（linux / linux-lts / linux-zen / "
                               "linux-hardened 等）/ no supported kernel")
            return True

        def install_headers():
            return Shell.pacman(" ".join(headers))

        names, open_supported, legacy580_supported = detect_nvidia_gpu()
        if not names:
            Picker.message("NVIDIA 显卡驱动", ["未检测到 NVIDIA 显卡。"])
            return CANCELLED
        if not open_supported:
            lines = [f"检测到旧显卡：{'; '.join(names)}", "不支持旧卡驱动安装。"]
            if legacy580_supported:
                lines.append("请手动安装版本化驱动：nvidia-580xx-dkms + nvidia-580xx-utils")
            else:
                lines.append("请手动安装对应版本化驱动（如 470xx 等更老分支）")
            Picker.message("NVIDIA 显卡驱动", lines)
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
            # 注意不能用 pacman -Q <name> 判断冲突包：它会把 provides 也当成已安装
            # （例如 nvidia-open-dkms 提供 nvidia-open / nvidia-dkms，重装时会去删
            # 不存在的目标而报“未找到目标”）。这里精确比对本地包名。
            installed = set(Shell.capture("pacman -Qq 2>/dev/null").split())
            conflicts = ("nvidia-dkms", "nvidia", "nvidia-open",
                         "nvidia-580xx-dkms", "nvidia-580xx-utils",
                         "nvidia-580xx-settings")
            to_remove = [p for p in conflicts if p in installed]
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
            # 只移除 HOOKS 里的 kms token：旧实现 s/ *kms *// 会把两侧空格一起吃成
            # modconfkeyboard 这种粘连钩子，这里顺便修复旧 bug 留下的残迹。
            cmd = (
                "sed -i -E '/^HOOKS=/ {"
                " s/modconfkeyboard/modconf keyboard/g;"
                " s/ kms / /g;"
                " s/\\(kms /\\(/g;"
                " s/ kms\\)/)/g;"
                " s/\\(kms\\)/()/g"
                " }' /etc/mkinitcpio.conf")
            return Shell.sudo(cmd)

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
