"""分类目录：把各步骤类组装成可交互的分类列表。"""
from .model import Category, Step
from .steps.backend import BackendSteps
from .steps.basic import BasicSteps
from .steps.coding import CodingSteps
from .steps.desktop import DesktopSteps
from .steps.gpu import GpuSteps
from .steps.kvm import KvmSteps
from .steps.login_manager import LoginManagerSteps
from .steps.patch import PatchSteps
from .steps.rescue import RescueSteps
from .steps.terminal import TerminalSteps


class Catalog:
    @staticmethod
    def build():
        return [
            Category("基础初始化 / Basic Initialization", [
                Step("AUR 助手 / AUR Helper (yay / paru)", BasicSteps.aur),
                Step("系统拓展组件 / System Extensions", BasicSteps.extensions),
                Step("Kitty 字体 / Kitty Font", BasicSteps.kitty_font),
                Step("NTFS 增强工具 / NTFS Enhanced Tools", BasicSteps.ntfs),
                Step("雾凇拼音 / Rime-ice Input Method", BasicSteps.rime),
                Step("dux-files 文件管理器 / Dux Files File Manager", BasicSteps.dux_files),
            ]),
            Category("桌面安装 / Desktop Install", [
                Step("niri 核心组件 / Niri Core Components", DesktopSteps.core),
            ]),
            Category("Shell 安装 / Shell Install", [
                Step("安装 Dux Shell（原 DMS，pacman/yay）/ Install Dux Shell (formerly DMS) via pacman/yay",
                     DesktopSteps.register_dms),
                Step("安装 Noctalia Shell（pacman）/ Install Noctalia Shell via pacman",
                     DesktopSteps.install_noctalia),
                Step("安装 Mandara Shell（尝鲜，需要 yay）/ Install Mandara Shell (experimental, requires yay)",
                     DesktopSteps.install_mandara),
            ], warning=[
                "⚠️ Dux Shell / Noctalia Shell / Mandara Shell 可相互切换；切换会禁用其他 Shell 并调整/覆盖配置",
                "⚠️ Dux Shell / Noctalia Shell / Mandara Shell can be switched; switching disables the other shells and adjusts/overwrites configs",
                "⚠️ Mandara Shell 为尝鲜功能，可能有兼容问题 / Mandara Shell is experimental — use at your own risk",
                "⌨️ 检测到 DMS 配置时沿用可映射的 DMS 快捷键（跳过冲突键位），否则为已安装终端绑定 Mod+T/Mod+Return / Reuse DMS keybinds without conflicts when DMS config exists, otherwise bind Mod+T/Mod+Return to an installed terminal",
            ]),
            Category("KVM 安装 / KVM Install", [
                Step("KVM 虚拟化 / KVM Virtualization", KvmSteps.install),
            ]),
            Category("显卡驱动安装 / GPU Drivers", [
                Step("NVIDIA 显卡驱动 / NVIDIA Graphics Driver", GpuSteps.nvidia),
                Step("Intel 核显驱动 / Intel Integrated Graphics", GpuSteps.intel),
                Step("AMD 核显驱动 / AMD Integrated Graphics", GpuSteps.amd),
            ], warning=[
                "⚠️ 仅自动处理 Turing（GTX 1650）及更新显卡（nvidia-open-dkms）",
                "⚠️ Pascal 及更早只提示不安装，需手动装 nvidia-580xx-dkms 等版本化包",
                "⚠️ Only Turing (GTX 1650)+ is handled; Pascal and older are notice-only — install versioned packages manually",
            ]),
            Category("终端美化 / Terminal Beautification", [
                Step("启用 Zsh 终端 / Enable Zsh Shell", TerminalSteps.zsh),
                Step("Antidote 插件管理器 / Antidote Plugin Manager", TerminalSteps.antidote),
                Step("Starship 提示符 / Starship Prompt", TerminalSteps.starship),
                Step("fastfetch 配置 / fastfetch Configuration", TerminalSteps.fastfetch_config),
                Step("配置 fastfetch 启动 / Configure fastfetch on startup", TerminalSteps.fastfetch_startup),
                Step("Kitty 背景透明度 / Kitty Background Opacity", TerminalSteps.kitty_opacity),
            ]),
            Category("登录管理器 / Login Manager（ly）", [
                Step("安装 ly / Install ly", LoginManagerSteps.install),
                Step("配置并启用 / Configure & enable", LoginManagerSteps.enable),
                Step("登录信息行 / Info Line Text", LoginManagerSteps.info_text),
            ]),
            Category("辅助工具 / Auxiliary Tools", [
                Step("选择应用启动 / Pick App & Launch", BackendSteps.app_backend),
                Step("Timeshift 升级前快照与恢复 / Timeshift Pre-Upgrade & Restore", PatchSteps.timeshift),
                Step("软件包事务跟踪与卸载 / Package Transaction Tracking & Uninstall",
                     PatchSteps.uninstall_by_txn),
                Step("隐藏依赖包启动项 / Hide Dependency Launcher Entries",
                     PatchSteps.hide_dependency_launchers),
                Step("UU 加速器安装 / UU Accelerator Install", PatchSteps.uu),
            ]),
            Category("编程初始化 / Coding Setup", [
                Step("初始化 Git / Initialize Git", CodingSteps.git_init),
                Step("串口权限（uucp 组）/ Serial Port Access (uucp)", CodingSteps.serial_access),
                Step("STM32CubeMX 窗口修复（AWT）/ STM32CubeMX AWT Fix", CodingSteps.stm32cubemx_fix),
                Step("ST-LINK 探针权限（udev）/ ST-LINK Probe Access (udev)", CodingSteps.stlink_udev),
                Step("PlatformIO udev 规则（含 Pico）/ PlatformIO udev Rules (incl. Pico)",
                     CodingSteps.platformio_udev),
            ], warning=[
                "⚠️ 除非需要，否则不要碰这些设置",
                "⚠️ Do not touch these unless needed",
            ]),
            Category("救援模式 / Rescue Mode", [
                Step("清理 pacman 锁 / Clear Pacman Lock", RescueSteps.clear_pacman_lock),
                Step("刷新镜像源 / Refresh Mirrors", RescueSteps.refresh_mirrors),
                Step("重建密钥环 / Rebuild Keyring", RescueSteps.rebuild_keyring),
                Step("重新生成 initramfs / Regenerate Initramfs", RescueSteps.regenerate_initramfs),
                Step("更新引导 / Update Bootloader", RescueSteps.update_bootloader),
                Step("离线更新引导（Live / arch-chroot）/ Update Bootloader Offline",
                     RescueSteps.update_bootloader_offline),
                Step("恢复 Timeshift 快照 / Restore Timeshift Snapshot", RescueSteps.restore_timeshift),
            ], warning=[
                "⚠️ 救援操作会修改系统配置或引导，请确认当前环境与目标分区后再执行",
                "⚠️ Rescue actions modify system files or boot configuration — verify the target first",
            ]),
            Category("更新 ArchInit / Update ArchInit", [
                Step("更新 ArchInit / Update ArchInit", PatchSteps.update_archinit),
            ]),
        ]
