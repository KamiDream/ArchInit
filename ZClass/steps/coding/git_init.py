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
    """配置 Git 用户名/邮箱，并生成 ed25519 SSH 密钥对（无口令）。"""
    if not Shell.which("git"):
        Status.set("❌ 未安装 git，请先安装 git / git not installed")
        return False

    cur_name = Shell.capture("git config --global user.name 2>/dev/null").strip()
    cur_email = Shell.capture("git config --global user.email 2>/dev/null").strip()

    name = Picker.prompt(
        "Git 用户名 / Git user.name",
        initial=cur_name,
        subtitle="git config --global user.name · Enter 保存 · Esc 取消 / "
                 "Enter to save, Esc to cancel")
    if name is None:
        return CANCELLED
    name = name.strip()
    if not name:
        Status.set("❌ Git 用户名不能为空 / Git user.name cannot be empty")
        return False

    email = Picker.prompt(
        "Git 邮箱 / Git user.email",
        initial=cur_email,
        subtitle="git config --global user.email · 同时作为 SSH 公钥注释 / "
                 "also used as the SSH key comment")
    if email is None:
        return CANCELLED
    email = email.strip()
    if not email or "@" not in email:
        Status.set("❌ 请输入有效的邮箱 / please enter a valid email")
        return False

    ssh_dir = os.path.join(HOME, ".ssh")
    key_path = os.path.join(ssh_dir, "id_ed25519")
    pub_path = key_path + ".pub"
    state = {"existed": False}

    def config_git():
        rc1, out1 = Shell.capture_all(
            f"git config --global user.name {shlex.quote(name)}")
        rc2, out2 = Shell.capture_all(
            f"git config --global user.email {shlex.quote(email)}")
        if rc1 != 0 or rc2 != 0:
            return False, Shell.brief(out1 + out2)
        got_name = Shell.capture("git config --global user.name").strip()
        got_email = Shell.capture("git config --global user.email").strip()
        if got_name != name or got_email != email:
            return False, "git 配置校验失败 / verification failed"
        return True

    def gen_key():
        if os.path.isfile(key_path):
            state["existed"] = True
            return True
        os.makedirs(ssh_dir, mode=0o700, exist_ok=True)
        try:
            os.chmod(ssh_dir, 0o700)
        except OSError:
            pass
        ok, out = Shell.quiet(
            "ssh-keygen -q -t ed25519 -C " + shlex.quote(email) +
            " -f " + shlex.quote(key_path) + " -N ''")
        if not ok:
            return False, Shell.brief(out)
        if not (os.path.isfile(key_path) and os.path.isfile(pub_path)):
            return False, "密钥文件未生成 / key files missing"
        return True

    ok = TaskView.run("编程初始化 · Git / Git Setup", [
        ("写入 Git 用户名与邮箱 / set git user.name & user.email", config_git),
        ("生成 SSH 公钥与私钥（ed25519）/ generate SSH key", gen_key),
    ])
    if ok:
        key_msg = "已存在，未覆盖" if state["existed"] else "已生成"
        Status.set(f"✅ Git 已配置（{name} <{email}>），~/.ssh/id_ed25519 {key_msg} / configured")
    else:
        Status.set("❌ Git 初始化失败 / failed")
    return ok
