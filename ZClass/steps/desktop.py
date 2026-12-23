"""分类：桌面安装 / Desktop Install。

本分类按“直接输出到终端”的方式执行（不使用任务面板），
命令的进度与输出都留在终端上，方便看清安装脚本在做什么。
"""
from ..shell import Shell
from ..style import Style

MANDARA_AUR_PKG = "mandara-bin"


class DesktopSteps:
    @staticmethod
    def register_dms():
        print(">>> Registering Dux Shell as a user service dependency of Niri...")
        print("    Running the official installer (needs a real tty)...")
        ok = Shell.run_in_tty("curl -fsSL https://install.duxlabs.dev | sh")
        if not ok:
            print(Style.yellow("    ⚠️  安装脚本未成功完成 / the installer did not finish"))
        return ok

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
        print("    ✅ Mandara Shell 已安装；首次使用请运行 `mandara setup` 接入合成器 / "
              "run `mandara setup` to connect it to your compositor")
        return True
