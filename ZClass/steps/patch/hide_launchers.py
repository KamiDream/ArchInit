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


SYSTEM_APP_DIR = "/usr/share/applications"
USER_APP_DIR = os.path.join(HOME, ".local/share/applications")

LAUNCHER_MARKER = "# Managed by ArchInit — hidden dependency launcher entry"

def _desktop_files(root):
    if not os.path.isdir(root):
        return []
    found = []
    for dirpath, _dirnames, filenames in os.walk(root):
        for name in sorted(filenames):
            if name.endswith(".desktop"):
                found.append(os.path.join(dirpath, name))
    return sorted(found)


def _desktop_field(path, key):
    section = ""
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            for line in f:
                s = line.strip()
                if s.startswith("[") and s.endswith("]"):
                    section = s
                    continue
                if section == "[Desktop Entry]" and s.startswith(key + "="):
                    return s.split("=", 1)[1].strip()
    except OSError:
        return ""
    return ""


def _is_hidden_override(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.readline().strip() == LAUNCHER_MARKER
    except OSError:
        return False


def _hidden_override_paths():
    return [path for path in _desktop_files(USER_APP_DIR)
            if _is_hidden_override(path)]


def _launcher_candidates():
    """列出可由本步骤隐藏的启动项：[(源文件, 用户覆盖目标, 所属包, 名称)]。"""
    deps = {line.strip() for line in
            Shell.capture("pacman -Qdq 2>/dev/null").splitlines() if line.strip()}
    if not deps:
        return [], "无法获取依赖包列表 / failed to query dependency packages"
    out = []
    seen = set()
    for src in _desktop_files(SYSTEM_APP_DIR):
        if (_desktop_field(src, "NoDisplay").lower() == "true"
                or _desktop_field(src, "Hidden").lower() == "true"):
            continue
        owners = {
            line.strip()
            for line in Shell.capture(
                f"pacman -Qoq {shlex.quote(src)} 2>/dev/null").splitlines()
            if line.strip()
        }
        # 多属主时 pacman 会输出多行；只有所有属主都是依赖包才算候选，
        # 避免把显式安装包的文件一并隐藏
        if not owners or not owners.issubset(deps):
            continue
        rel = os.path.relpath(src, SYSTEM_APP_DIR)
        target = os.path.join(USER_APP_DIR, rel)
        if target in seen:
            continue
        if os.path.exists(target) and not _is_hidden_override(target):
            # 用户自己的覆盖文件或其它步骤写入的（如 Nautilus），保留
            continue
        seen.add(target)
        name = (_desktop_field(src, "Name")
                or os.path.splitext(os.path.basename(src))[0])
        out.append((src, target, ", ".join(sorted(owners)), name))
    return out, ""


def _hidden_override_content(original):
    lines = [LAUNCHER_MARKER]
    inserted = False
    for line in original.splitlines():
        if line.strip().startswith("NoDisplay="):
            continue
        lines.append(line)
        if not inserted and line.strip() == "[Desktop Entry]":
            lines.append("NoDisplay=true")
            inserted = True
    if not inserted:
        lines.insert(1, "NoDisplay=true")
    return "\n".join(lines) + "\n"


def _refresh_desktop_db():
    if Shell.which("update-desktop-database") and os.path.isdir(USER_APP_DIR):
        Shell.capture_all(
            f"update-desktop-database {shlex.quote(USER_APP_DIR)} 2>/dev/null || true")


def _remove_hidden_overrides():
    removed = 0
    for path in _hidden_override_paths():
        try:
            os.remove(path)
            removed += 1
        except OSError:
            pass
    if os.path.isdir(USER_APP_DIR):
        for dirpath, _dirnames, _filenames in os.walk(USER_APP_DIR, topdown=False):
            if os.path.abspath(dirpath) == os.path.abspath(USER_APP_DIR):
                continue
            try:
                os.rmdir(dirpath)
            except OSError:
                pass
        _refresh_desktop_db()
    return removed


def run():
    hidden_now = _hidden_override_paths()
    state = (f"已隐藏 {len(hidden_now)} 项 / {len(hidden_now)} hidden" if hidden_now
             else "未启用 / disabled")
    rows = [
        ("启用隐藏 / Enable", "先列出候选清单勾选要隐藏的依赖包启动项"),
        ("停用（恢复原样）/ Disable", "删除 ArchInit 创建的隐藏覆盖文件"),
    ]
    idx = Picker.choose(
        "隐藏依赖包启动项 / Hide Dependency Launcher Entries", rows,
        initial=0, subtitle=f"当前状态 / Current: {state}", show_filter=False,
        notice="⚠️ 仅隐藏 pacman 依赖包提供的启动项；不改系统文件，可随时停用恢复 / "
               "hides only launchers from pacman dependency packages; system files untouched")
    if not isinstance(idx, int):
        return CANCELLED

    info = {"count": 0}
    if idx == 0:
        candidates, err = _launcher_candidates()
        if err:
            Picker.message("隐藏依赖包启动项 / Hide Dependency Launcher Entries", [err])
            return False
        if not candidates:
            Status.set("ℹ️ 没有可隐藏的依赖包启动项 / nothing to hide")
            return True
        crows = [
            (name, f"{pkg} · {os.path.relpath(src, SYSTEM_APP_DIR)}")
            for src, _target, pkg, name in candidates
        ]
        picked = Picker.choose(
            "选择要隐藏的启动项 / Choose Launchers to Hide", crows,
            initial=0, multi=True, preselected=set(range(len(crows))),
            subtitle="空格勾选/取消 · Enter 确认 · Esc 取消（默认全选）/ "
                     "Space toggles, Enter confirms, Esc cancels (all checked by default)")
        if not isinstance(picked, list):
            return CANCELLED
        selected = [candidates[i] for i in picked if 0 <= i < len(candidates)]

        def enable_hide():
            _remove_hidden_overrides()
            hidden = 0
            for src, target, _pkg, _name in selected:
                try:
                    with open(src, encoding="utf-8", errors="replace") as f:
                        original = f.read()
                except OSError as e:
                    return False, f"读取失败 / read failed: {src}: {e}"
                os.makedirs(os.path.dirname(target), exist_ok=True)
                Shell.write_file(target, _hidden_override_content(original))
                hidden += 1
            _refresh_desktop_db()
            info["count"] = hidden
            return True

        def verify():
            got = _hidden_override_paths()
            if len(got) != info["count"]:
                return False, (f"数量不一致 / count mismatch: "
                               f"{len(got)} != {info['count']}")
            for path in got:
                if "NoDisplay=true" not in Shell.read_file(path):
                    return False, f"缺少 NoDisplay=true: {path}"
            return True

        ok = TaskView.run("辅助工具 · 隐藏依赖包启动项 / Hide Dependency Launchers", [
            ("隐藏所选项 / hide selected launchers", enable_hide),
            ("刷新并校验 / refresh & verify", verify),
        ])
        if ok and info["count"]:
            Status.set(f"✅ 已隐藏 {info['count']} 个启动项，重启启动器或重新登录后生效 / "
                       f"hidden {info['count']} entries")
        elif ok:
            Status.set("✅ 没有隐藏任何启动项 / nothing hidden")
        else:
            Status.set("❌ 隐藏依赖包启动项失败 / failed")
        return ok

    def remove_hidden():
        info["count"] = _remove_hidden_overrides()
        return True

    def verify_removed():
        if _hidden_override_paths():
            return False, "仍存在隐藏覆盖文件 / hidden overrides remain"
        return True

    ok = TaskView.run("辅助工具 · 隐藏依赖包启动项 / Hide Dependency Launchers", [
        ("移除 ArchInit 创建的隐藏覆盖 / remove hidden overrides", remove_hidden),
        ("校验恢复原样 / verify removal", verify_removed),
    ])
    Status.set(f"✅ 已恢复 {info['count']} 个启动项（重启启动器或重新登录后生效）/ "
               f"restored {info['count']} entries" if ok
               else "❌ 恢复启动项失败 / failed")
    return ok
