"""分类：修补工具 / Patch Tools。"""
import os
import shlex
import shutil
import time

from ..config import HOME, ROOT_DIR, USER
from ..shell import Shell
from ..status import Status
from ..taskview import TaskView
from .login_manager import LY_UNIT, alias_unit, clear_stale_alias, enabled_dm

XDG_DIRS = (
    'XDG_DESKTOP_DIR="$HOME/Desktop"\n'
    'XDG_DOWNLOAD_DIR="$HOME/Downloads"\n'
    'XDG_TEMPLATES_DIR="$HOME/Templates"\n'
    'XDG_PUBLICSHARE_DIR="$HOME/Public"\n'
    'XDG_DOCUMENTS_DIR="$HOME/Documents"\n'
    'XDG_MUSIC_DIR="$HOME/Music"\n'
    'XDG_PICTURES_DIR="$HOME/Pictures"\n'
    'XDG_VIDEOS_DIR="$HOME/Videos"\n'
    'XDG_PROJECTS_DIR="$HOME/Projects"\n'
)

NAME_MAP = (
    ("XDG_DESKTOP_DIR", "Desktop"),
    ("XDG_DOWNLOAD_DIR", "Downloads"),
    ("XDG_TEMPLATES_DIR", "Templates"),
    ("XDG_PUBLICSHARE_DIR", "Public"),
    ("XDG_DOCUMENTS_DIR", "Documents"),
    ("XDG_MUSIC_DIR", "Music"),
    ("XDG_PICTURES_DIR", "Pictures"),
    ("XDG_VIDEOS_DIR", "Videos"),
    ("XDG_PROJECTS_DIR", "Projects"),
)


class PatchSteps:
    # ── UU 加速器 ──
    @classmethod
    def uu(cls):
        def make_dir():
            ok, out = Shell.sudo("mkdir -p /home/deck")
            if not ok:
                return False, Shell.brief(out)
            return Shell.sudo(f"chown {shlex.quote(USER)} /home/deck")

        def install():
            # 官方脚本可能要求交互，放到独立 pty 里跑（保证有控制终端）
            with TaskView.terminal():
                ok = Shell.run_in_tty("curl -s uudeck.com | sudo bash")
            return ok, "安装脚本未成功完成 / installer did not finish"

        ok = TaskView.run("修补工具 · UU 加速器 / UU Accelerator", [
            ("创建 /home/deck 并授权 / create & chown", make_dir),
            ("下载并运行官方安装脚本 / run installer", install),
        ])
        Status.set("✅ UU 加速器已安装 / installed" if ok
                   else "❌ UU 加速器安装未完成 / install not finished")
        return ok

    # ── XDG 用户目录转英文 ──
    @staticmethod
    def _parse_xdg_dirs(path):
        d = {}
        for line in Shell.read_file(path).splitlines():
            line = line.strip()
            if line.startswith("XDG_") and "=" in line:
                k, v = line.split("=", 1)
                v = v.strip().strip('"').replace("$HOME", HOME)
                d[k.strip()] = v
        return d

    @classmethod
    def xdg(cls):
        conf = os.path.join(HOME, ".config/user-dirs.dirs")
        state = {"bak": "", "old": {}, "migrated": 0, "failed": []}

        def backup_and_write():
            if os.path.isfile(conf):
                state["bak"] = conf + ".bak." + str(int(time.time()))
                shutil.copyfile(conf, state["bak"])
                state["old"] = cls._parse_xdg_dirs(state["bak"])
            Shell.write_file(
                conf,
                "# This file is written by ArchInit (archinit.py)\n"
                "# XDG user directories with English names\n"
                "# System locale remains Chinese (zh_CN.UTF-8)\n"
                "#\n" + XDG_DIRS)
            return True

        def migrate():
            for key, en_name in NAME_MAP:
                en_path = os.path.join(HOME, en_name)
                old_path = state["old"].get(key, "")
                if not old_path or old_path == en_path or not os.path.isdir(old_path):
                    continue
                os.makedirs(en_path, exist_ok=True)
                try:
                    entries = os.listdir(old_path)
                except OSError:
                    entries = []
                for name in entries:
                    try:
                        shutil.move(os.path.join(old_path, name), os.path.join(en_path, name))
                    except OSError as e:
                        state["failed"].append(f"{name}: {e}")
                try:
                    os.rmdir(old_path)
                except OSError:
                    pass
                state["migrated"] += 1
            return True

        def sync():
            Shell.capture_all("xdg-user-dirs-update 2>/dev/null || true")
            return True

        ok = TaskView.run("修补工具 · XDG 目录转英文 / Migrate XDG Dirs", [
            ("安装 xdg-user-dirs", lambda: Shell.pacman("xdg-user-dirs")),
            ("备份并写入英文路径配置 / backup & write config", backup_and_write),
            ("迁移旧目录内容 / migrate contents", migrate),
            ("同步 xdg-user-dirs / sync", sync),
        ])
        if ok:
            msg = f"✅ XDG 已转英文名（迁移 {state['migrated']} 个目录）/ migrated {state['migrated']}"
            if state["bak"]:
                msg += f" · 备份 backup: {os.path.basename(state['bak'])}"
            if state["failed"]:
                msg += f" · ⚠️ {len(state['failed'])} 个文件移动失败 / some moves failed"
            Status.set(msg)
        else:
            Status.set("❌ XDG 目录迁移失败 / migration failed")
        return ok

    # ── Fcitx5 环境变量 ──
    @classmethod
    def fcitx(cls):
        conf_dir = os.path.join(HOME, ".config/environment.d")
        conf = os.path.join(conf_dir, "fcitx.conf")

        def write_conf():
            if os.path.isfile(conf):
                shutil.copyfile(conf, conf + ".bak." + str(int(time.time())))
            os.makedirs(conf_dir, exist_ok=True)
            Shell.write_file(conf,
                             "# Fcitx5 input method environment variables\n"
                             "XMODIFIERS=@im=fcitx5\n"
                             "#GTK_IM_MODULE=fcitx5\n"
                             "QT_IM_MODULE=fcitx5\n"
                             "SDL_IM_MODULE=fcitx5\n")
            return True

        ok = TaskView.run("修补工具 · Fcitx5 输入法环境变量 / Fcitx5 IM Env", [
            (f"写入 {conf}", write_conf),
        ])
        Status.set("✅ Fcitx5 环境变量已配置，重新登录后生效 / re-login to apply" if ok
                   else "❌ Fcitx5 环境变量写入失败 / failed")
        return ok

    # ── 卸除 LightDM ──
    LIGHTDM_PKGS = ("lightdm", "lightdm-gtk-greeter", "lightdm-webkit2-greeter")
    LIGHTDM_DIRS = ("/usr/share/lightdm-webkit", "/usr/local/share/lightdm-webkit",
                    "/etc/lightdm")

    @classmethod
    def remove_lightdm(cls):
        """把 LightDM 整套清掉（包 / 服务 / 配置 / WebKit 主题目录）。

        前提是系统上已经有别的登录管理器在跑（ly / greetd / sddm / gdm），
        否则删掉 LightDM 就没登录器了 —— 这时提示先去「登录管理器」。
        LightDM 会在卸载前由这一步自己停用，不需要手动处理。
        """
        def check_other_dm():
            unit = enabled_dm()
            if unit:
                return True
            return False, "没有已启用的登录管理器，先跑「登录管理器 → 配置并启用」/ enable a greeter first"

        def disable():
            Shell.sudo("systemctl disable lightdm")   # 不存在也无所谓
            return True

        def uninstall():
            pkgs = [p for p in cls.LIGHTDM_PKGS if Shell.installed(p)]
            if not pkgs:
                return True
            ok, out = Shell.pacman(" ".join(pkgs), "-Rns --noconfirm")
            return ok, Shell.brief(out)

        def cleanup():
            for path in cls.LIGHTDM_DIRS:
                Shell.sudo(f"rm -rf {path}")
            return True

        def verify():
            left = [p for p in cls.LIGHTDM_PKGS if Shell.installed(p)]
            if left:
                return False, "仍安装着 " + ", ".join(left)
            if Shell.ok("systemctl is-enabled lightdm"):
                return False, "lightdm 仍设为开机启动 / still enabled"
            return True

        ok = TaskView.run("修补工具 · 卸除 LightDM / Remove LightDM", [
            ("确认已有其它登录管理器 / another DM enabled", check_other_dm),
            ("停用 lightdm 服务 / disable service", disable),
            ("卸载 lightdm 相关包 / remove packages", uninstall),
            ("清理主题与配置目录 / clean up dirs", cleanup),
            ("校验 / verify", verify),
        ])
        Status.set("✅ LightDM 已卸除，开机直接用已启用的登录器 / removed" if ok
                   else "❌ 卸除未完成 / not removed")
        return ok

    # ── 只保留 ly ──
    RIVAL_PKGS = (
        ("lightdm", ("lightdm", "lightdm-gtk-greeter", "lightdm-webkit2-greeter")),
        ("greetd", ("greetd", "greetd-regreet", "cage")),
        ("sddm", ("sddm",)),
        ("gdm", ("gdm",)),
    )
    RIVAL_DIRS = ("/etc/lightdm", "/etc/greetd",
                  "/var/log/lightdm", "/var/log/greetd")
    # greetd-regreet 建的服务账号，卸包后不会自动删；注意它的 home 是 "/"，
    # 所以只能 `userdel`，绝对不能带 -r（否则会去删 /）
    RIVAL_USERS = ("greeter",)

    @classmethod
    def keep_ly_only(cls):
        """只留 ly：停用并卸掉 greetd / lightdm / sddm / gdm。

        先 `disable` 对手：这一下会顺带删掉它们的 `display-manager.service` 软链。
        然后卸包、清配置目录。当前会话如果是旧登录器拉起的，卸包不会把它
        踢掉（进程还跑在内存里），重启后就只剩 ly 了。
        """
        def check_ly():
            if not Shell.ok(f"systemctl is-enabled {LY_UNIT}"):
                return False, "ly 还没启用，先去「登录管理器 → 配置并启用」/ enable ly first"
            return True

        def disable():
            for unit, _ in cls.RIVAL_PKGS:
                if Shell.ok(f"systemctl is-enabled {unit}"):
                    Shell.sudo(f"systemctl disable {unit}")
            return clear_stale_alias(LY_UNIT)

        def uninstall():
            pkgs = [p for _, group in cls.RIVAL_PKGS for p in group
                    if Shell.installed(p)]
            if not pkgs:
                return True
            ok, out = Shell.pacman(" ".join(pkgs), "-Rns --noconfirm")
            return ok, Shell.brief(out)

        def cleanup():
            for path in cls.RIVAL_DIRS:
                Shell.sudo(f"rm -rf {path}")
            for user in cls.RIVAL_USERS:
                if Shell.ok(f"id -u {user}"):
                    Shell.sudo(f"userdel {user}")
                Shell.sudo(f"rm -f /var/spool/mail/{user}")
            return True

        def verify():
            left_units = [u for u, _ in cls.RIVAL_PKGS
                          if Shell.ok(f"systemctl is-enabled {u}")]
            if left_units:
                return False, "仍设为开机启动 / still enabled: " + ", ".join(left_units)
            left_pkgs = [p for _, group in cls.RIVAL_PKGS for p in group
                         if Shell.installed(p)]
            if left_pkgs:
                return False, "仍安装着 / still installed: " + ", ".join(left_pkgs)
            left_users = [u for u in cls.RIVAL_USERS if Shell.ok(f"id -u {u}")]
            if left_users:
                return False, "服务账号未删 / leftover user: " + ", ".join(left_users)
            name = alias_unit()
            if name and name != f"{LY_UNIT}.service":
                return False, f"display-manager.service 仍指向 {name} / points elsewhere"
            if not Shell.ok(f"systemctl is-enabled {LY_UNIT}"):
                return False, "ly 未设为开机启动 / ly not enabled"
            return True

        ok = TaskView.run("修补工具 · 只保留 ly / Keep ly Only", [
            ("确认 ly 已启用 / ly enabled", check_ly),
            ("停用并清掉旧软链 / disable rivals & stale alias", disable),
            ("卸载其它登录器 / remove packages", uninstall),
            ("清理旧配置目录 / clean config dirs", cleanup),
            ("校验只剩 ly / verify", verify),
        ])
        Status.set("✅ 现在只剩 ly，重启后生效 / only ly left — reboot" if ok
                   else "❌ 清理未完成 / cleanup failed")
        return ok

    # ── 登录失败锁定（pam_faillock）──
    FAILLOCK_CONF = "/etc/security/faillock.conf"

    @classmethod
    def faillock(cls):
        """放宽 pam_faillock 的阈值并清除当前用户的失败记录。

        默认 deny=3 / unlock_time=600：登录界面点错三次就要等 10 分钟，
        而且 sudo 也走同一套 PAM，锁住后连 sudo 都用不了。
        """
        conf = cls.FAILLOCK_CONF
        backup = conf + ".archinit.bak"
        content = (
            "# Managed by ArchInit — 放宽登录失败锁定 / relaxed login failure lockout\n"
            "# 原默认：deny = 3, unlock_time = 600\n"
            "deny = 5\n"
            "unlock_time = 120\n"
            "fail_interval = 900\n"
        )

        def reset():
            ok, out = Shell.sudo(
                f"faillock --reset --user {shlex.quote(USER)}")
            return ok, Shell.brief(out)

        def write_conf():
            if not Shell.ok(f"test -e {backup}"):
                Shell.sudo(f"cp -an {conf} {backup}")
            Shell.sudo_write(conf, content)
            return True

        def verify():
            if not Shell.ok(f"grep -q '^deny = 5' {conf}"):
                return False, "deny 未写入 / deny not written"
            if not Shell.ok(f"grep -q '^unlock_time = 120' {conf}"):
                return False, "unlock_time 未写入 / unlock_time not written"
            return True

        ok = TaskView.run("修补工具 · 登录失败锁定 / faillock Limits", [
            ("清除当前用户失败记录 / reset failures", reset),
            (f"备份并放宽 {conf} / relax thresholds", write_conf),
            ("校验 / verify", verify),
        ])
        Status.set("✅ 已放宽为 5 次 / 2 分钟（原 3 次 / 10 分钟）/ relaxed to 5 tries, 2 min" if ok
                   else "❌ 设置失败 / failed")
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
