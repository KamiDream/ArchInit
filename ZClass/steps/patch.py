"""工具步骤：更新 ArchInit。"""
import os
import shlex

from ..config import ROOT_DIR
from ..shell import Shell
from ..status import Status
from ..taskview import TaskView


class PatchSteps:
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
