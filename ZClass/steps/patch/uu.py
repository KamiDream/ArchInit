"""辅助工具步骤。"""
import json
import os
import re
import shlex
import sys

from ...config import HOME, ROOT_DIR, USER
from ...model import CANCELLED
from ...picker import Picker
from ...shell import Shell
from ...status import Status
from ...taskview import TaskView

def run():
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
