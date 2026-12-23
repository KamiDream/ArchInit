"""分类：桌面安装 / Desktop Install。

本分类按“直接输出到终端”的方式执行（不使用任务面板），
命令的进度与输出都留在终端上，方便确认安装过程。
"""
from ..shell import Shell
from ..style import Style

DMS_PACKAGE = "dux-shell"


class DesktopSteps:
    @staticmethod
    def register_dms():
        print(f">>> Installing Dux Shell (DMS) via package manager: {DMS_PACKAGE}")
        if Shell.ok(f"pacman -Si {DMS_PACKAGE} >/dev/null 2>&1"):
            print(f"    pacman -S --needed --noconfirm {DMS_PACKAGE}")
            ok, out = Shell.pacman(DMS_PACKAGE)
        elif Shell.which("yay"):
            print("    dux-shell not found in repos; trying AUR dux-shell-git via yay...")
            ok, out = Shell.quiet_user("yay -S --needed --noconfirm dux-shell-git")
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
        print("    ✅ Dux Shell 已安装 / installed")
        if not any(Shell.which(c) for c in ("niri", "Hyprland", "mango")):
            print(Style.yellow(
                "    ⚠️  未检测到受支持的合成器（niri / Hyprland / mango），已跳过 `dms setup`；"
                "安装合成器后可手动运行 `dms setup` / "
                "skipped dms setup — install a supported compositor first, then run `dms setup`"))
            return True
        print(">>> Running `dms setup` (interactive config deployment)...")
        setup_ok = Shell.run_in_tty("dms setup")
        if not setup_ok:
            print(Style.yellow(
                "    ⚠️  `dms setup` 未完成；可稍后手动运行 `dms setup` / "
                "setup did not finish — run `dms setup` manually later"))
            return False
        print("    ✅ Dux Shell 已安装并完成 `dms setup` / installed and configured")
        return True
