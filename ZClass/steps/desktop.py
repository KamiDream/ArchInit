"""分类：桌面安装 / Desktop Install。

本分类按“直接输出到终端”的方式执行（不使用任务面板），
命令的进度与输出都留在终端上，方便看清安装脚本在做什么。
"""
from ..shell import Shell
from ..style import Style

MANDARA_INSTALL_CMD = r"""sh -c 'f=$(mktemp) && trap "rm -f -- \"\$f\"" 0 && curl --proto =https -fL https://thehamdiz.github.io/mandara/install.sh -o "$f" && sh "$f" "$@"' sh"""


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
        print(">>> Installing Mandara Shell via the official installer...")
        print("    Running the official installer (needs a real tty)...")
        ok = Shell.run_in_tty(MANDARA_INSTALL_CMD)
        if not ok:
            print(Style.yellow("    ⚠️  Mandara 安装脚本未成功完成 / the installer did not finish"))
        return ok
