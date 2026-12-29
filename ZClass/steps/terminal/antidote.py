"""终端美化步骤。"""
import os
import re
import shlex
import shutil

from ...config import HOME, ROOT_DIR, USER
from ...model import CANCELLED
from ...picker import Picker
from ...shell import Shell
from ...status import Status
from ...taskview import TaskView


ANTIDOTE_BLOCK = """
# === Antidote Start ===
source ~/.antidote/antidote.zsh
antidote load ~/.zsh_plugins.txt

# ─── 命令历史记录配置（仅记录用户主动输入的命令）────────────
HISTFILE=~/.zsh_history
HISTSIZE=100000
SAVEHIST=100000
setopt SHARE_HISTORY           # 在多个终端会话间实时共享历史
setopt HIST_EXPIRE_DUPS_FIRST  # 历史存满时优先删除重复项
setopt HIST_IGNORE_ALL_DUPS    # 若新命令与历史重复则删除旧条目
setopt HIST_IGNORE_DUPS        # 连续重复的命令只保留一条
setopt HIST_IGNORE_SPACE       # 忽略以空格开头的命令（如自动运行的脚本）
setopt HIST_REDUCE_BLANKS      # 去除命令中多余的空格
setopt HIST_NO_FUNCTIONS       # 不记录函数定义
setopt HIST_NO_STORE           # 不记录 history 命令本身

# ─── 补全初始化（必须在 antidote load 之后）────────────────
autoload -Uz compinit && compinit -C

# ─── 补全系统配置：启用方向键菜单选择 ─────────────────────
# 核心：按 Tab 后使用 ↑/↓ 方向键自由选择补全项
# ("menu select" 是让用户能用方向键导航的关键配置）
zstyle ':completion:*' menu select

# 补全列表颜色
zstyle ':completion:*' list-colors ''
zstyle ':completion:*' list-prompt '%S%l 个匹配项 %s'

# 智能大小写匹配(例:README 输入 readme 也能匹配）
zstyle ':completion:*' matcher-list 'm:{a-zA-Z}={A-Za-z}' 'r:|=*' 'l:|=* r:|=*'

# 补全描述美化
zstyle ':completion:*:descriptions' format '%U%F{cyan}── %d ──%f%u'
zstyle ':completion:*:messages' format ' %F{red}── %d ──%f'
zstyle ':completion:*:warnings' format ' %F{yellow}── 无匹配结果 ──%f'
zstyle ':completion:*:corrections' format '%U%F{green}── %d ──%f%u'

# 分组显示（先显示普通补全，再显示额外说明）
zstyle ':completion:*' group-name ''
zstyle ':completion:*' verbose yes

# 缓存提升性能
zstyle ':completion:*' use-cache on
zstyle ':completion:*' cache-path ~/.zsh/cache
# === Antidote End ===
"""


def run():
    def check_zsh():
        if Shell.which("zsh"):
            return True
        return False, "未安装 zsh，请先执行上一步 / zsh not installed"

    def cleanup():
        shutil.rmtree(os.path.join(HOME, ".antidote"), ignore_errors=True)
        zshrc = os.path.join(HOME, ".zshrc")
        txt = Shell.read_file(zshrc)
        txt = re.sub(r"^# === Antidote Start ===$.*?^# === Antidote End ===$\n?",
                     "", txt, flags=re.DOTALL | re.MULTILINE)
        Shell.write_file(zshrc, txt)
        return True

    def clone():
        ok, out = Shell.quiet(
            "git clone --depth=1 https://github.com/mattmc3/antidote.git ~/.antidote")
        return ok, Shell.brief(out)

    def plugins():
        Shell.write_file(os.path.join(HOME, ".zsh_plugins.txt"),
                         "zsh-users/zsh-completions\n"
                         "zsh-users/zsh-autosuggestions\n"
                         "zdharma-continuum/fast-syntax-highlighting\n")
        return True

    def append_block():
        Shell.write_file(os.path.join(HOME, ".zshrc"), ANTIDOTE_BLOCK, append=True)
        return True

    ok = TaskView.run("终端美化 · Antidote 插件管理器 / Antidote", [
        ("检查 zsh / check zsh", check_zsh),
        ("清理旧的 Antidote 配置 / cleanup", cleanup),
        ("克隆 antidote / clone", clone),
        ("写入 ~/.zsh_plugins.txt", plugins),
        ("写入 ~/.zshrc 配置块 / append config", append_block),
    ])
    Status.set("✅ Antidote 已配置，重新打开终端生效 / configured" if ok
               else "❌ Antidote 配置失败 / failed")
    return ok
