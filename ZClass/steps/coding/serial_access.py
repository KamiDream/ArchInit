"""编程初始化步骤。"""
import os
import shlex

from ...config import HOME, USER
from ...model import CANCELLED
from ...picker import Picker
from ...shell import Shell
from ...status import Status
from ...taskview import TaskView

def run():
    """开启/关闭当前用户的串口权限（uucp 组）。"""
    if not Shell.ok("getent group uucp >/dev/null 2>&1"):
        Status.set("❌ 系统中没有 uucp 组 / uucp group missing")
        return False

    def in_uucp():
        groups = Shell.capture(f"id -nG {shlex.quote(USER)}").split()
        return "uucp" in groups

    currently_in = in_uucp()
    rows = [
        ("开启串口权限 / Enable",
         "将当前用户加入 uucp 组 / add current user to uucp"),
        ("关闭串口权限 / Disable",
         "将当前用户移出 uucp 组 / remove current user from uucp"),
    ]
    subtitle = (
        f"当前状态 / Current: {'已在 uucp 组 / in uucp' if currently_in else '不在 uucp 组 / not in uucp'}")
    idx = Picker.choose("串口权限（uucp 组）/ Serial Port Access", rows,
                        initial=0, subtitle=subtitle, show_filter=False)
    if not isinstance(idx, int):
        return CANCELLED

    if idx == 0:
        def enable():
            if in_uucp():
                return True
            ok, out = Shell.sudo(f"usermod -aG uucp {shlex.quote(USER)}")
            if not ok:
                return False, Shell.brief(out)
            if not in_uucp():
                return False, "加入 uucp 组校验失败 / verification failed"
            return True

        ok = TaskView.run("编程初始化 · 串口权限 / Serial Port", [
            ("将当前用户加入 uucp 组 / add user to uucp", enable),
        ])
        Status.set("✅ 串口权限已开启（加入 uucp 组），重新登录后生效 / enabled — re-login to apply"
                   if ok else "❌ 开启串口权限失败 / failed")
        return ok

    def disable():
        if not in_uucp():
            return True
        ok, out = Shell.sudo(f"gpasswd -d {shlex.quote(USER)} uucp")
        if not ok:
            return False, Shell.brief(out)
        if in_uucp():
            return False, "移出 uucp 组校验失败 / verification failed"
        return True

    ok = TaskView.run("编程初始化 · 串口权限 / Serial Port", [
        ("将当前用户移出 uucp 组 / remove user from uucp", disable),
    ])
    Status.set("✅ 串口权限已关闭（移出 uucp 组），重新登录后生效 / disabled — re-login to apply"
               if ok else "❌ 关闭串口权限失败 / failed")
    return ok
