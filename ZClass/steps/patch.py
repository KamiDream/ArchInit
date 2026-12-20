"""工具步骤：更新 ArchInit。"""
import os
import shlex

from ..config import ROOT_DIR, USER
from ..shell import Shell
from ..status import Status
from ..taskview import TaskView


class PatchSteps:
    # ── UU 加速器 ──
    @classmethod
    def uu(cls):
        state = {"exit_ok": True}

        def make_dir():
            ok, out = Shell.sudo("mkdir -p /home/deck")
            if not ok:
                return False, Shell.brief(out)
            return Shell.sudo(f"chown {shlex.quote(USER)} /home/deck")

        def install():
            # 官方脚本可能要求交互，放到独立 pty 里跑（保证有控制终端）
            with TaskView.terminal():
                ok = Shell.run_in_tty("curl -s uudeck.com | sudo bash")
            # 最后一步是手机扫码，脚本退出码不能可靠判断是否安装成功；
            # 这里不把非 0 退出当成安装失败，下面用状态行提示用户以扫码结果为准。
            state["exit_ok"] = ok
            return True

        ok = TaskView.run("辅助工具 · UU 加速器 / UU Accelerator", [
            ("创建 /home/deck 并授权 / create & chown", make_dir),
            ("下载并运行官方安装脚本（最后一步扫码）/ run installer (QR)", install),
        ])
        if ok:
            if state["exit_ok"]:
                Status.set("✅ UU 安装脚本已执行完成（最后一步请在手机端扫码确认）/ "
                           "script finished — confirm via QR flow")
            else:
                Status.set("ℹ️ UU 安装脚本已结束（退出码非 0，最后一步需扫码；"
                           "请以脚本提示/手机端为准）/ script ended — check QR flow")
        else:
            Status.set("❌ UU 加速器安装步骤未完成 / install step failed")
        return ok

    # ── 更新 ArchInit ──
    @classmethod
    def update_archinit(cls):
        """在仓库目录里 `git pull` 更新脚本本体（不用删目录重新克隆）。

        `--ff-only`：只接受快进合并，历史冲突时宁可失败也不乱合；
        `--autostash`：本地有未提交改动时先暂存、拉完再弹回去。
        拉完提示重开脚本（当前进程用的是旧代码）。
        """
        repo = shlex.quote(ROOT_DIR)

        def check_repo():
            if not Shell.which("git"):
                return False, "未安装 git / git not found"
            if not os.path.isdir(os.path.join(ROOT_DIR, ".git")):
                return False, f"{ROOT_DIR} 不是 git 仓库 / not a git checkout"
            return True

        def pull():
            ok, out = Shell.quiet(f"git -C {repo} pull --ff-only --autostash")
            if not ok:
                return False, Shell.brief(out)
            _, head = Shell.capture_all(
                f"git -C {repo} log -1 --pretty=%h\\ %s")
            return True, head

        ok = TaskView.run("更新 ArchInit / Update ArchInit", [
            ("检查 git 仓库 / check repo", check_repo),
            ("git pull --ff-only --autostash", pull),
        ])
        Status.set("✅ ArchInit 已更新，重开脚本生效 / updated — restart the script" if ok
                   else "❌ 更新失败（本地修改冲突或无网络）/ update failed")
        return ok
