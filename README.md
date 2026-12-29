# 🚀 ArchInit

[![GitHub](https://img.shields.io/badge/GitHub-KamiDream/ArchInit-181717?logo=github)](https://github.com/KamiDream/ArchInit)

**EN** — Arch Linux one-click initialization script built around the [Niri](https://github.com/YaLTeR/niri) scrolling tiling window manager.
**ZH** — 基于 [Niri](https://github.com/YaLTeR/niri) 平铺窗口管理器的 Arch Linux 开发环境一键初始化脚本。

适用于新装 Arch Linux 后，快速搭建包含中文输入、虚拟化、NVIDIA 驱动、终端美化等完整开发工作环境。
Designed for a fresh Arch Linux installation to quickly set up a complete development environment.

## 🖥️ 系统要求 / System Requirements

- **Arch Linux**（已安装并正常启动 / installed and booted）（个人习惯是archinstall时桌面不安装）
- 请确保已经安装 git 和 vim，如果没有安装请运行 `sudo pacman -S vim git`
- 需要 **Python 3**（标准库自带 `curses`，Arch 默认已安装 / bundled with Arch, no extra packages needed）
- 已拥有 `sudo` 权限的普通用户（**不要以 root 身份运行** / **do not run as root**）
- 网络连接正常 / Working internet connection

---

> ⚠️ **免责声明 / Disclaimer**
>
> **使用本项目即表示您已接受并同意自行承担一切风险。**
> **By using this project, you acknowledge and agree to assume all risks.**
>
> · 本免责声明以最新版 README 为准。
> · 本项目按"原样"提供，不附带任何明示或暗示的保证。作者不保证本程序能在所有设备上正常运行，也不对因使用本程序造成的任何直接或间接损失、数据丢失、系统损坏或其他后果承担责任。
>
> · This disclaimer is governed by the latest version of this README.
> · This project is provided "as is" without warranty of any kind. The author makes no guarantees that it will work correctly on all devices, and shall not be held liable for any direct or indirect damages, data loss, system damage, or other consequences arising from its use.

---

## 🚀 使用方法 / Usage

### 克隆运行 / Clone & Run

```bash
git clone https://github.com/KamiDream/ArchInit.git
cd ArchInit
python3 archinit.py
```

> ⚠️ **注意 / Note**：
>
> - **`archinit.py`**：统一交互式安装器（Python 3 + 标准库 `curses`，**零第三方依赖**）。启动后先进**主题风格的启动页**（`ArchInit_KamiDream` 品牌 + `═` 分隔线）：sudo 已缓存则短暂展示后进主菜单，需要密码则**直接在启动页里输**（掩码显示，不切屏）；进去后用 ↑/↓ 选择分类，Enter 进入；分类内再用 ↑/↓ 选择步骤，Enter 执行，q/Esc 返回上一级。执行步骤时会自动退出全屏界面，回到普通终端，`pacman`/`chsh`/`kitten`/`sudo` 等交互均正常。
>   Unified interactive installer (Python 3 + stdlib `curses`, **no third-party dependencies**). It starts with a **branded splash screen** (the `ArchInit_KamiDream` title with `═` rules): if sudo is already cached it lingers briefly and opens the menu, otherwise the sudo password is entered **right on the splash screen** (masked, no screen switching). Then pick a **category** with ↑/↓ + Enter; inside a category, pick a step with ↑/↓ + Enter, q/Esc to go back. When a step runs, it drops out of the full-screen UI back to the normal terminal so `pacman`/`chsh`/`kitten`/`sudo` work interactively.
>
> 步骤结束后的等待提示为**单键响应**：`Enter` 继续、`q` 或 `ESC` 直接返回菜单（无需再按回车）。
> After a step finishes, the wait prompt takes a **single key**: `Enter` continues, `q` or `ESC` returns to the menu immediately.

> sudo 密码只需在启动页输一次：之后所有命令都在**同一个「无 tty」上下文**里以 `sudo -n` 执行（sudo 凭证默认按 tty 记录，换了 tty 就会重新要密码）；命令内部再用 `script` 分配 pty，所以 pacman 的进度条/百分比照样能显示。
> The sudo password is asked only once, on the splash screen: afterwards every command runs with `sudo -n` inside the same **no-tty context** (sudo tickets are per-tty by default, so a different tty would ask again); each command still gets a pty via `script`, so pacman progress bars and percentages keep working.
>
> 步骤的运行提示/错误/结果都显示在界面内（任务面板、选择器顶部的黄色提示行、主界面底部的状态行），不会直接刷到终端上；底部状态行按任意键消失。
> Step hints, errors and results are shown **inside the UI** (task panel, yellow notice line in the picker, status line at the bottom) instead of being printed to the terminal; any key dismisses the status line.
>
> 大部分步骤在**任务面板**里执行（`✅`/`⏳`/`❌` 清单，命令输出不落到终端）；执行中的任务会在清单下方显示一个**进度区（最近几行）**：同一个包的进度原地刷新、不同包依次往上累积，**包含下载百分比、已下载大小与速度**；spinner 与耗时显示在**右下角（双实线下方）**（如 `nvidia-utils  [#####] 45%  68.2 MiB  5.1 MiB/s`）。失败时停在该步并给出原因；只有本身就需要真实终端/全屏交互的步骤（如 UU 加速器安装脚本）会临时把终端交还给它，结束后自动回到面板。
> Most steps run inside a **task panel** (a `✅`/`⏳`/`❌` checklist; command output never reaches the terminal). The running task shows a **progress area (last few lines)**: progress bars refresh in place for the same package while different packages stack upwards, including **download percentage, transferred size and speed**; the spinner and elapsed time sit in the **bottom-right corner, under the `═` rule** (e.g. `nvidia-utils  [#####] 45%  68.2 MiB  5.1 MiB/s`). On failure the panel stops on that step with the reason; only steps that need a real terminal or full-screen interaction (such as the UU Accelerator installer) hand the terminal back temporarily.
>
> 十一大分类（原混合安装已拆分为 KVM 安装 / 显卡驱动安装 / 终端美化，步骤完全保留；原「修补工具」大部分已改为 FAQ 中的手动命令）：
> - **🧱 基础初始化 / Basic Initialization**：AUR 助手、系统拓展组件、Kitty 字体、NTFS 增强工具、雾凇拼音、dux-files 文件管理器（dux-files-bin）
> - **🖥️ 桌面安装 / Desktop Install**：niri 核心组件（含 niri 合成器、密钥库、xdg-desktop-portal-gnome）
> - **🐚 Shell 安装 / Shell Install**：安装 Dux Shell（原 DMS，pacman/yay）、Noctalia Shell（pacman）或 Mandara Shell（尝鲜，yay），可相互切换
> - **💻 KVM 安装 / KVM Install**：KVM 虚拟化
> - **🎮 显卡驱动安装 / GPU Drivers**：NVIDIA、Intel 核显、AMD 核显
> - **✨ 终端美化 / Terminal Beautification**：Zsh、Antidote、Starship、fastfetch、Kitty 透明度
> - **🔐 登录管理器 / Login Manager**：ly（安装、配置启用含 KamiDream 字符画与调色板、登录信息行）
> - **🔀 辅助工具 / Auxiliary Tools**：选择应用启动、Timeshift 升级前快照与恢复、隐藏依赖包启动项、安装 UU 加速器
> - **💻 编程初始化 / Coding Setup**：初始化 Git（用户名、邮箱、SSH 密钥）、串口权限（uucp 组）、STM32CubeMX 窗口修复（AWT）、ST-LINK 探针权限（udev）、PlatformIO udev 规则（含 Pico）
> - **🛠️ 救援模式 / Rescue Mode**：清理 pacman 锁、刷新镜像源、重建密钥环、重新生成 initramfs、更新引导、离线更新引导（Live / arch-chroot）、恢复 Timeshift 快照
> - **🔄 更新 ArchInit / Update ArchInit**：直接 `git pull` 更新脚本本体
>
> Eleven categories (the former "Mix Install" is split into KVM Install / GPU Drivers / Terminal Beautification; steps fully preserved; the former "Patch Tools" are now manual commands in the FAQ):
> - **Basic Initialization**: AUR helper, system extensions, Kitty font, NTFS tools, Rime-ice, dux-files file manager (dux-files-bin)
> - **Desktop Install**: Niri core components (incl. niri compositor, keyring, xdg-desktop-portal-gnome)
> - **Shell Install**: Install Dux Shell (formerly DMS) via pacman/yay, Noctalia Shell via pacman, or Mandara Shell (experimental) via yay; switch between them by re-running the other step
> - **KVM Install**: KVM virtualization
> - **GPU Drivers**: NVIDIA, Intel iGPU, AMD iGPU
> - **Terminal Beautification**: Zsh, Antidote, Starship, fastfetch, Kitty opacity
> - **Login Manager**: ly (install, configure & enable with the KamiDream dot-matrix art and console palette, info line text)
> - **Auxiliary Tools**: Pick an app and launch it on a chosen backend, Timeshift pre-upgrade snapshot & restore, hide dependency launcher entries, install UU Accelerator
> - **Coding Setup**: Initialize Git (user name, email, SSH key), serial port access (uucp group), STM32CubeMX AWT fix, ST-LINK probe access (udev), PlatformIO udev rules (incl. Pico)
> - **Rescue Mode**: Clear pacman lock, refresh mirrors, rebuild keyring, regenerate initramfs, update bootloader, offline bootloader update (Live / arch-chroot), restore a Timeshift snapshot
> - **Update ArchInit**: Updates the script itself in place with `git pull`
>
> 建议顺序：先「基础初始化」→「桌面安装」→「Shell 安装」→「登录管理器」→ 按需 KVM / 显卡驱动 / 终端美化 → 可选「辅助工具」「编程初始化」「更新 ArchInit」。
> Suggested order: Basic Initialization → Desktop Install → Shell Install → Login Manager → optional KVM / GPU Drivers / Terminal Beautification → optional Auxiliary Tools / Coding Setup / Update ArchInit.

---

### 🧱 基础初始化 / Basic Initialization

> 对应 `archinit.py` 主菜单「基础初始化 / Basic Initialization」分类；实现见 [`ZClass/steps/basic/`](ZClass/steps/basic/)。
> Maps to the "Basic Initialization" category in `archinit.py`; implementation in [`ZClass/steps/basic/`](ZClass/steps/basic/).

#### Step 1: AUR 助手 / AUR Helper (yay / paru)

| 操作 / Action                           | 说明 / Description                                                                                                                                                            |
| --------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 🌐 配置教育网联合镜像站 / Configure CERNET mirror | 关闭 `reflector.service` / `reflector.timer` 自动更新，将 `/etc/pacman.d/mirrorlist` 写为 `Server = https://mirrors.cernet.edu.cn/archlinux/$repo/os/$arch`（一次配置，后续不会被覆盖）/ Disable reflector auto-update and write the CERNET federation mirror to `/etc/pacman.d/mirrorlist` (configure once, never overwritten) |
| ⚙️ 配置 pacman 源 / Configure pacman repos | 启用 `[multilib]`、添加 `[archlinuxcn]` 源（中科大、清华、哈工大、华为云镜像）/ Enable `[multilib]`, add `[archlinuxcn]` source |
| 📦 安装 AUR 助手 / Install AUR helpers     | `base-devel`、`yay`、`paru`、`clash-verge-rev` |
| 🔄 更新系统 / System upgrade               | `pacman -Syyu`（刷新软件列表并更新系统到最新）/ Sync package lists and upgrade the system |

#### Step 2: 系统拓展组件 / System Extensions

| 操作 / Action                                | 说明 / Description                                                                                                                                                                                                                                                                     |
| -------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 📦 安装基础包 / Install base packages           | `fastfetch`, `fcitx5-im`（中文输入法 / Chinese input）、`fcitx5-rime`、`fuse2`、`vim`、`firefox`、`udisks2`（可移动设备挂载 / removable media mounting） |
| 🔧 设置默认文件管理器 / Set default file manager | 将 `dev.duxlabs.files.desktop` 设为 `inode/directory` 的默认处理程序 / Set `dev.duxlabs.files.desktop` as the default handler for `inode/directory` |
| 🧹 NTFS 工具说明 / NTFS tools note | NTFS 修复/恢复工具集由 `ntfsprogs-plus` 提供（本分类 Step 4 安装），它与 `ntfs-3g` 冲突、只装其一；可用 `sudo ntfsfix -d /dev/sdXN` 清除 Windows 未安全弹出导致的脏盘标志 / NTFS repair/recovery tools are provided by `ntfsprogs-plus` (installed in Step 4 of this category), which conflicts with `ntfs-3g` (install only one); use `sudo ntfsfix -d /dev/sdXN` to clear the dirty flag from an unsafe Windows eject |
| 💾 自动挂载守护进程 / Auto-mount daemon          | 安装 `udiskie` 与 `gvfs`，并注册 systemd user 服务 `/usr/bin/udiskie`（`Restart=on-failure`）实现「插入即自动挂载」；`gvfs` 同时供 dux-files 访问网络共享 / Install `udiskie` & `gvfs`, enable a systemd user service for `/usr/bin/udiskie` (WM-independent); `gvfs` also lets dux-files access network shares |
| 🌐 配置 locale / Configure locale               | 自动取消注释 `/etc/locale.gen` 中的 `zh_CN.UTF-8`，运行 `locale-gen`，设置系统 locale / Auto-uncomment `zh_CN.UTF-8` in `/etc/locale.gen`, run `locale-gen`, set system locale |
| 🔤 安装字体 / Install fonts | `wqy-microhei`、`noto-fonts-cjk`、`ttf-jetbrains-mono-nerd`、`noto-fonts-emoji`、`inter-font`（中文字体、Nerd 字体与界面字体）/ Chinese, Nerd and UI fonts |
| 📁 配置 XDG 用户目录 / Configure XDG user dirs  | 安装 `xdg-user-dirs`，以英文 locale 运行 `xdg-user-dirs-update`，生成英文文件夹名（Desktop、Downloads 等），系统 locale 保持中文 / Install `xdg-user-dirs`, run `xdg-user-dirs-update` with English locale so folder names are English, system locale stays Chinese |

#### Step 3: Kitty 字体 / Kitty Font

| 操作 / Action | 说明 / Description |
| --- | --- |
| 🎨 安装字体 / Install font | `pacman -S kitty ttf-jetbrains-mono-nerd`（同时保证 Kitty 已安装）/ also makes sure Kitty itself is installed |
| ✏️ 写入配置 / Write config | 把 `font_family JetBrainsMono Nerd Font Mono` 写进 `~/.config/kitty/kitty.conf`（先清掉旧的 `font_family` 行，幂等）。**不再跑交互式 `kitten choose-fonts`** —— 它在 TTY（纯控制台）里会卡死（Enter 不生效、q 也退不出去）/ Sets `font_family JetBrainsMono Nerd Font Mono` in `~/.config/kitty/kitty.conf` (old `font_family` lines are stripped first; idempotent). **The interactive `kitten choose-fonts` is gone** — it hangs on a plain TTY |

> 重启 Kitty 生效。想换字体就改 `kitty.conf` 里的 `font_family`（可用家族名：`JetBrainsMono Nerd Font`、`JetBrainsMono Nerd Font Mono`、`JetBrainsMono Nerd Font Propo`），`fc-list | grep -i jetbrains` 可以看有哪些。
> Restart Kitty to apply. To switch fonts edit `font_family` in `kitty.conf`; `fc-list | grep -i jetbrains` lists the available families.

#### Step 4: NTFS 增强工具 / NTFS Enhanced Tools

| 操作 / Action                            | 说明 / Description |
| ---------------------------------------- | ------------------ |
| 🧹 安装 ntfsprogs-plus / Install toolset  | 通过 AUR 助手安装 `ntfsprogs-plus`（增强版 NTFS 修复/恢复工具集，含 `ntfsfix` 增强、`ntfsundelete`、`ntfsdump` 等）；与 `ntfs-3g` 冲突、只装其一 / Install `ntfsprogs-plus` via the AUR helper; conflicts with `ntfs-3g` (install only one) |

#### Step 5: 雾凇拼音 / Rime-ice Input Method

| 操作 / Action                         | 说明 / Description |
| ------------------------------------- | ------------------ |
| 🀄 安装雾凇拼音 / Install Rime-ice       | 通过 `yay -S rime-ice-pinyin-git` 安装雾凇拼音输入法词库 / Install Rime-ice input method dictionary |
| 📋 复制 Fcitx5 配置 / Copy Fcitx5 config | 将 [`fcitx5/default.custom.yaml`](fcitx5/default.custom.yaml) 复制到 `~/.local/share/fcitx5/rime/default.custom.yaml` / Copy Fcitx5 Rime-ice config |

#### Step 6: dux-files 文件管理器 / Dux Files File Manager

| 操作 / Action | 说明 / Description |
| --- | --- |
| 📦 安装 dux-files-bin / Install dux-files-bin | 通过 AUR 助手安装 `dux-files-bin`（Dux Labs 的 Wayland 文件管理器，基于 Quickshell，自带归档、搜索、设备与 portal 文件选择器支持）/ Install `dux-files-bin` via the AUR helper (Wayland file manager from Dux Labs built with Quickshell, with built-in archive, search, devices and portal file chooser support) |

---

### 🖥️ 桌面安装 / Desktop Install

> 对应 `archinit.py` 主菜单「桌面安装 / Desktop Install」分类；实现见 [`ZClass/steps/desktop/`](ZClass/steps/desktop/)。
> Maps to the "Desktop Install" category in `archinit.py`; implementation in [`ZClass/steps/desktop/`](ZClass/steps/desktop/).

#### Step 1: niri 核心组件 / Niri Core Components

| 操作 / Action                        | 说明 / Description                                                              |
| ------------------------------------ | ------------------------------------------------------------------------------- |
| 📦 安装核心组件 / Install core packages | `niri`（Wayland 合成器 / Wayland compositor）、`kimageformats`（KDE 图像格式插件 / KDE image format plugins）、`power-profiles-daemon`（电源管理 / power management）、`cava`（终端音频可视化 / audio visualizer） |
| 🖼️ 安装 xdg-desktop-portal-gnome | `xdg-desktop-portal-gnome`（niri 下 GTK/GNOME 应用的桌面门户后端：文件选择器、截图、全局搜索等 / desktop portal backend for GTK/GNOME apps under niri） |
| 🙈 隐藏 Nautilus 启动菜单入口 / Hide Nautilus from launcher | `xdg-desktop-portal-gnome` 依赖 `nautilus`，会多出一个「Files」启动器入口；不能卸载该包，写用户级 `~/.local/share/applications/org.gnome.Nautilus.desktop`（`NoDisplay=true`）在启动菜单中隐藏它 / `xdg-desktop-portal-gnome` depends on `nautilus`, which adds a "Files" launcher entry; the package can't be removed, so a user-level `~/.local/share/applications/org.gnome.Nautilus.desktop` (`NoDisplay=true`) hides it from menus |
| 🔐 安装密钥库 / Install keyring packages | `gnome-keyring`、`libsecret`、`seahorse`（密钥环守护进程、Secret Service API 库、图形化管理工具；重新登录后 `gnome-keyring-daemon` 自动启动 / keyring daemon, Secret Service API library, GUI manager; starts on next login） |

---

### 🐚 Shell 安装 / Shell Install

> 对应 `archinit.py` 主菜单「Shell 安装 / Shell Install」分类；实现见 [`ZClass/steps/desktop/`](ZClass/steps/desktop/)。
> Maps to the "Shell Install" category in `archinit.py`; implementation in [`ZClass/steps/desktop/`](ZClass/steps/desktop/).
>
> 本分类的三个步骤都在**任务面板**里执行，进度与结果集中显示在 TUI 内（安装包通过 pacman/yay 进度行展示）。
> All three steps in this category run inside the **task panel**, keeping progress and results in the TUI (package installation progress is shown via pacman/yay progress lines).
>
> ⚠️ **Dux Shell / Noctalia Shell / Mandara Shell 可相互切换；重新执行对应步骤会禁用其他 Shell 并调整/覆盖配置 / Dux Shell, Noctalia Shell and Mandara Shell can be switched by re-running the desired step, which disables the other shells and adjusts/overwrites configs.**
>
> ⚠️ **Mandara Shell 为尝鲜功能，可能有兼容问题 / Mandara Shell is experimental — use at your own risk.**
>
> ⌨️ **快捷键：检测到 DMS 的 `~/.config/niri/dms/binds.kdl` 时，Noctalia / Mandara 会沿用其中可映射的 DMS 键位（写入 `~/.config/niri/archinit-binds.kdl`），并自动跳过与现有 niri 配置（含 Mandara 生成的 `niri.kdl`）冲突的键位；若没有 DMS 配置，则至少把 `Mod+T` / `Mod+Return` 绑定到已安装的终端（也会替换 niri 默认指向未安装 `alacritty` 的绑定）/ Shortcuts: when `~/.config/niri/dms/binds.kdl` exists, Noctalia/Mandara reuse convertible DMS keybinds via `~/.config/niri/archinit-binds.kdl` while skipping chords already bound by the niri config (including Mandara's generated `niri.kdl`); if there is no DMS config, `Mod+T` / `Mod+Return` are at least bound to an installed terminal (also replacing niri's default binding to an uninstalled `alacritty`).**
>
> 如需安装后自动配置（Dux 为 `dms setup headless`，Noctalia 为 niri `spawn-at-startup`，Mandara 为 `mandara setup`），请先确保已安装受支持的合成器（可先运行「桌面安装 → niri 核心组件」安装 niri，再回到本分类）。
> To let post-install configuration run automatically (`dms setup headless` for Dux, niri `spawn-at-startup` for Noctalia, `mandara setup` for Mandara), make sure a supported compositor is installed first (e.g. run Desktop Install → Niri Core Components to install niri, then come back to Shell Install).

#### Step 1: 安装 Dux Shell（原 DMS，pacman/yay）/ Install Dux Shell (formerly DMS) via pacman/yay

| 操作 / Action | 说明 / Description |
| --- | --- |
| 📦 安装 Dux Shell / Install Dux Shell | 优先通过官方仓库 `pacman -S --needed --noconfirm dux-shell matugen` 安装（同时装动态取色依赖 `matugen`）；若仓库中找不到则用 `yay -S --needed --noconfirm dux-shell-git matugen`（AUR 开发版）。不运行官方交互式安装脚本；安装完成后，若检测到 niri / Hyprland / mango 会自动执行非交互的 `dms setup headless --compositor <检测到的合成器> --skip-existing`（检测到 kitty/ghostty/alacritty 时附带 `--terminal`）。若已有 niri 配置但没有引入 `dms/`，会改用 `--force` 备份后重新部署；若 `dms.service` 没有随 niri 启动，会补 `systemctl --user add-wants niri.service dms`，失败则回退追加 `spawn-at-startup "dms" "run"`。切换时会先移除 niri 配置中的 Mandara include 与 Noctalia `spawn-at-startup`；若配置没有 `dms/` 引入则会用 `--force` 备份后覆盖为 DMS 配置 / Prefers `pacman -S --needed --noconfirm dux-shell matugen` (installing the dynamic theming dependency `matugen`); falls back to `yay -S --needed --noconfirm dux-shell-git matugen` if unavailable. The official interactive installer is not run; after installation, a non-interactive `dms setup headless --compositor <detected> --skip-existing` (with `--terminal` when kitty/ghostty/alacritty is detected) runs automatically if niri / Hyprland / mango is detected. If an existing niri config has no `dms/` includes, it is backed up and redeployed with `--force`; if `dms.service` is not started with niri, `systemctl --user add-wants niri.service dms` is applied, falling back to appending `spawn-at-startup "dms" "run"`. When switching from Mandara or Noctalia, their niri include/autostart lines are removed first; if the config lacks `dms/` includes it is backed up and overwritten with the DMS config via `--force` |

#### Step 2: 安装 Noctalia Shell（pacman）/ Install Noctalia Shell via pacman

| 操作 / Action | 说明 / Description |
| --- | --- |
| 📦 安装 Noctalia Shell / Install Noctalia Shell | 通过官方仓库 `pacman -S --needed --noconfirm noctalia` 安装。安装后会禁用 DMS / Mandara 的 niri 集成与自启动、移除旧的 `archinit-binds.kdl` 引入，并在 `~/.config/niri/config.kdl` 确保有 `spawn-at-startup "noctalia"`；重新登录后生效。若检测到 `~/.config/niri/dms/binds.kdl`，会自动生成 `~/.config/niri/archinit-binds.kdl` 并引入 niri 配置，沿用可映射的 DMS 键位（跳过与现有 niri 绑定冲突的键位）；若无 DMS 配置则为已安装的终端配置 `Mod+T` / `Mod+Return`。其他 Noctalia 快捷键可按其文档补充 / Installs `noctalia` from the official repo, disables DMS/Mandara niri integration and autostart, removes the old `archinit-binds.kdl` include, and ensures `spawn-at-startup "noctalia"` exists in `~/.config/niri/config.kdl`; re-login to apply. If `~/.config/niri/dms/binds.kdl` exists, `~/.config/niri/archinit-binds.kdl` is generated and included to reuse convertible DMS keybinds (skipping chords already bound in niri); otherwise `Mod+T` / `Mod+Return` are bound to an installed terminal |

#### Step 3: 安装 Mandara Shell（尝鲜，需要 yay）/ Install Mandara Shell (experimental, requires yay)

| 操作 / Action | 说明 / Description |
| --- | --- |
| 📦 通过 yay 安装 Mandara Shell / Install via yay | 需要先在「基础初始化 → AUR 助手」安装 `yay`；执行 `yay -S --needed --noconfirm mandara-bin`。安装完成后自动执行非交互的 `mandara setup --compositor <检测到的合成器> --autostart` 接入合成器。切换时会移除 niri 配置中的 `dms/` include、Noctalia `spawn-at-startup`、旧的 `archinit-binds.kdl` 引入和 `dms.service` 自启动 wants，再由 `mandara setup` 生成完整的 Mandara 默认绑定并写入 include；若检测到 `~/.config/niri/dms/binds.kdl`，之后还会生成 `~/.config/niri/archinit-binds.kdl` 沿用可映射的 DMS 快捷键（跳过与 Mandara/现有 niri 绑定冲突的键位），无 DMS 配置则为已安装的终端配置 `Mod+T` / `Mod+Return`；重新登录后生效 / Requires `yay` (install it first via Basic Initialization → AUR Helper); runs `yay -S --needed --noconfirm mandara-bin`, then automatically runs non-interactive `mandara setup --compositor <detected> --autostart`. When switching from Dux Shell or Noctalia, DMS `dms/` includes, Noctalia autostart lines, the old `archinit-binds.kdl` include and `dms.service` autostart wants are removed before Mandara generates its full default binds and writes its include. If `~/.config/niri/dms/binds.kdl` exists, `~/.config/niri/archinit-binds.kdl` is then generated to reuse convertible DMS keybinds (skipping chords already bound by Mandara or the niri config); otherwise `Mod+T` / `Mod+Return` are bound to an installed terminal. Re-login to apply |

---

### 💻 KVM 安装 / KVM Install

> 对应 `archinit.py` 主菜单「KVM 安装 / KVM Install」分类；实现见 [`ZClass/steps/kvm/`](ZClass/steps/kvm/)。
> Maps to the "KVM Install" category in `archinit.py`; implementation in [`ZClass/steps/kvm/`](ZClass/steps/kvm/).

#### Step 1: KVM 虚拟化 / KVM Virtualization

| 操作 / Action                        | 说明 / Description                                                                                         |
| ------------------------------------ | ---------------------------------------------------------------------------------------------------------- |
| 💻 安装 KVM 组件 / Install KVM packages | `qemu-full`、`virt-manager`、`swtpm`、`dnsmasq`                                                    |
| ▶️ 启用服务 / Enable service            | 启用并启动 `libvirtd` 服务 / Enable and start `libvirtd`                                               |
| 🌐 配置网络 / Configure network         | 启动并设置 `default` 虚拟网络为自动启动 / Start and autostart the `default` virtual network            |
| 👤 用户权限 / User permissions          | 将当前用户加入 `libvirt` 组（需重新登录生效）/ Add current user to `libvirt` group (re-login required) |

---

### 🎮 显卡驱动安装 / GPU Drivers

> 对应 `archinit.py` 主菜单「显卡驱动安装 / GPU Drivers」分类；实现见 [`ZClass/steps/gpu/`](ZClass/steps/gpu/)。
> Maps to the "GPU Drivers" category in `archinit.py`; implementation in [`ZClass/steps/gpu/`](ZClass/steps/gpu/).
>
> ⚠️ **仅自动处理 Turing（GTX 1650）及更新的 NVIDIA 显卡（安装 `nvidia-open-dkms`）；Pascal / Maxwell / Volta 及更老显卡只提示不安装，需手动安装版本化包（如 `nvidia-580xx-dkms` + `nvidia-580xx-utils`，Kepler 等更老卡用 470xx 等更老分支）。**
> ⚠️ **Only Turing (GTX 1650) and newer NVIDIA GPUs are handled automatically (`nvidia-open-dkms`); Pascal / Maxwell / Volta and older are notice-only and need versioned packages manually (e.g. `nvidia-580xx-dkms` + `nvidia-580xx-utils`; Kepler and older need an older branch such as 470xx).**

#### Step 1: NVIDIA 显卡驱动 / NVIDIA Graphics Driver

| 操作 / Action                            | 说明 / Description                                                                                                                                                                                                                                                                                        |
| ---------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 🖥️ 检测显卡并选择驱动 / Detect GPU & choose driver | 通过 `lspci` 检测 NVIDIA 显卡：**Turing（GTX 1650 / RTX 20 系）及更新**弹出确认列表（安装 `nvidia-open-dkms` 或跳过）；**Pascal 及更早或未检测到显卡**只显示提示并返回，不会安装任何驱动 / Detects the NVIDIA GPU via `lspci`: **Turing (GTX 1650 / RTX 20 series)+** shows a confirmation list (install `nvidia-open-dkms` or skip); **Pascal and older, or no GPU detected**, shows a notice and returns without installing anything |
| 📦 安装内核头文件 / Install kernel headers  | **自动检测**已安装的内核（`linux` / `linux-lts` / `linux-zen` / `linux-hardened` / `linux-rt` / `linux-rt-lts`），按需安装对应的 headers；若未检测到任何内核则跳过并返回菜单 / **Auto-detect** installed kernels (`linux` / `linux-lts` / `linux-zen` / `linux-hardened` / `linux-rt` / `linux-rt-lts`), install matching headers only; skip with menu return if no kernel found |
| 🎮 安装 NVIDIA 驱动 / Install NVIDIA driver | 仅安装官方源 `nvidia-open-dkms` + `nvidia-utils` + `nvidia-settings`；会先移除冲突的旧驱动/legacy 包 / Installs only `nvidia-open-dkms` + `nvidia-utils` + `nvidia-settings` from the official repo; removes conflicting old/legacy driver packages first |
| ⚙️ 配置 initramfs / Configure initramfs     | 在 `/etc/mkinitcpio.conf` 中添加 nvidia 模块，**自动移除 HOOKS 中的 kms**（避免冲突），重新生成 initramfs / Add nvidia modules to `/etc/mkinitcpio.conf`, **auto-remove kms from HOOKS** (avoids conflict), regenerate initramfs          |

#### Step 2: Intel 核显驱动 / Intel Integrated Graphics

| 操作 / Action                          | 说明 / Description                                                                                                                                                                                           |
| -------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 🖥️ 安装 Intel 核显驱动 / Install drivers | `mesa`（OpenGL/Vulkan 驱动基础）、`vulkan-intel`（Intel Vulkan 驱动）、`intel-media-driver`（硬件视频编解码）、`mesa-utils`（`glxinfo` 等诊断工具）；已安装的包会自动跳过 / `mesa`, `vulkan-intel`, `intel-media-driver`, `mesa-utils`; already-installed packages are skipped |

#### Step 3: AMD 核显驱动 / AMD Integrated Graphics

| 操作 / Action                          | 说明 / Description                                                                                                                                                                                           |
| -------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 🖥️ 安装 AMD 核显驱动 / Install drivers | `mesa`（OpenGL/Vulkan 驱动基础）、`vulkan-radeon`（AMD Vulkan 驱动 RADV）、`libva-mesa-driver`（VA-API 硬件视频解码）、`mesa-utils`（`glxinfo` 等诊断工具）；已安装的包会自动跳过 / `mesa`, `vulkan-radeon`, `libva-mesa-driver`, `mesa-utils`; already-installed packages are skipped |

---

### ✨ 终端美化 / Terminal Beautification

> 对应 `archinit.py` 主菜单「终端美化 / Terminal Beautification」分类；实现见 [`ZClass/steps/terminal/`](ZClass/steps/terminal/)。
> Maps to the "Terminal Beautification" category in `archinit.py`; implementation in [`ZClass/steps/terminal/`](ZClass/steps/terminal/).

#### Step 1: 启用 Zsh 终端 / Enable Zsh Shell

| 操作 / Action                         | 说明 / Description                                                             |
| ------------------------------------- | ------------------------------------------------------------------------------ |
| 📦 安装 Zsh / Install Zsh                | `zsh`、`zsh-completions`                                                   |
| 🔄 更改默认 Shell / Change default shell | 将当前用户的默认 shell 切换为 Zsh / Switch current user's default shell to Zsh |
| 🎨 配置 Kitty / Configure Kitty          | 设置光标尾迹和闪烁效果 / Set cursor trail and blink effects                    |

#### Step 2: Antidote 插件管理器 / Antidote Plugin Manager

| 操作 / Action                          | 说明 / Description                                                                                                                                              |
| -------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 🧹 清理旧配置 / Clean up old config       | 删除 `~/.antidote`（如有），清理 `.zshrc` 中的 Antidote 引用 / Remove `~/.antidote` if exists, clean Antidote references from `.zshrc`                  |
| 📦 安装 Antidote / Install Antidote       | 通过 `git clone` 安装 Antidote 到 `~/.antidote` / Install Antidote via `git clone`                                                                        |
| ⚙️ 配置插件 / Configure plugins           | 创建 `~/.zsh_plugins.txt`，添加 `zsh-completions`、`zsh-autosuggestions`、`fast-syntax-highlighting` / Create plugin list file with recommended plugins |
| ⚙️ 配置 `.zshrc` / Configure `.zshrc` | 添加 `source ~/.antidote/antidote.zsh`、`antidote load` 和 `compinit` / Add Antidote source, load and compinit to `.zshrc`                              |

#### Step 3: Starship 提示符 / Starship Prompt

| 操作 / Action                              | 说明 / Description                                                                                                                                                       |
| ------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 📦 安装 Starship / Install Starship           | 通过 pacman 安装 Starship / Install Starship via pacman                                                                                                                  |
| 📋 复制配置 / Copy config                     | 将 `starship/starship.toml` 复制到 `~/.config/starship.toml` / Copy preset config                                                                                    |
| ⚙️ 配置 `~/.zshrc` / Configure `~/.zshrc` | 在 `.zshrc` 末尾追加 `eval "$(starship init zsh)"`（在 Antidote 配置块之后）/ Append `eval "$(starship init zsh)"` at end of `.zshrc` (after the Antidote block) |

> 🎨 Starship 主题源自 [Catppuccin Starship](https://github.com/catppuccin/starship/tree/main) 与 [TaouMou/starship-presets](https://github.com/TaouMou/starship-presets)，本人将这两个按照自己的喜好合并了一下。

#### Step 4: fastfetch 配置 / fastfetch Configuration

| 操作 / Action          | 说明 / Description                                                                                                                                |
| ---------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------- |
| 📋 复制配置 / Copy config | 将仓库中的 `fastfetch/config.jsonc` 复制到 `~/.config/fastfetch/` / Copy `fastfetch/config.jsonc` from the repo to `~/.config/fastfetch/` |

#### Step 5: 切换 fastfetch 开机自启 / Toggle fastfetch on Startup

| 操作 / Action                              | 说明 / Description                                                                                                                                                                                                                                                                                                                                                                                         |
| ------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 🔄 切换 `fastfetch` 自启 / Toggle fastfetch | 若 `.zshrc` 第一行是 `fastfetch`（或 ` fastfetch`）则删除之（关闭）；否则添加 ` fastfetch`（带前导空格，利用 `HIST_IGNORE_SPACE` 避免记入历史）为第一行（开启）/ If `.zshrc` first line is `fastfetch` (or ` fastfetch`), remove it (disable); otherwise prepend ` fastfetch` (with leading space — leverages `HIST_IGNORE_SPACE` to exclude from history) as the first line (enable) |

#### Step 6: Kitty 背景透明度 / Kitty Background Opacity

| 操作 / Action                   | 说明 / Description                                                                                                                                                                                                                           |
| ------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 🎨 调整背景透明度 / Adjust opacity | 弹出光标列表（↑/↓ 选择，当前值预先高亮）：`0.6` / `0.7` / `0.8`（默认）/ `0.9` / `1.0`，Esc 取消；选中后自动更新 `~/.config/kitty/kitty.conf` / Opens a cursor list (↑/↓, current value pre-highlighted): `0.6`/`0.7`/`0.8` (default)/`0.9`/`1.0`, Esc to cancel; updates `~/.config/kitty/kitty.conf` |

---
### 🔐 登录管理器 / Login Manager（ly）

> 对应 `archinit.py` 主菜单「登录管理器 / Login Manager（ly）」分类；实现见 [`ZClass/steps/login_manager/`](ZClass/steps/login_manager/)。
> Maps to the "Login Manager (ly)" category in `archinit.py`; implementation in [`ZClass/steps/login_manager/`](ZClass/steps/login_manager/).
>
> ly 是跑在 TTY 上的 TUI 显示管理器：依赖只有 `pam` / `libxcb`，包里就一个二进制，支持 24-bit 真彩、`.dur` 字符画动画、会话列表和关机/重启快捷键。配置文件 `/etc/ly/config.ini`，服务是模板单元 `ly@ttyN.service`。本工具用 **`.dur` 字符画**把 `KamiDream` 写成块字符艺术字（`Kami` 淡蓝、`Dream` 淡粉），居中放在登录框上方。
> ly is a TUI display manager on the TTY: only `pam` / `libxcb`, a single binary, 24-bit color, `.dur` character-art animations, session list and power keys. Config: `/etc/ly/config.ini`; service: `ly@ttyN.service`. This tool renders **`KamiDream` as block-letter art via a `.dur` file** (light blue `Kami`, light pink `Dream`), centered above the login box.
>
> ⚠️ 换登录器有把自己关在门外的风险：启用前确认 `ly@tty1` 起得来。出问题时在 TTY 里 `sudo systemctl disable ly@tty1` 再启用其它登录器，或看 `journalctl -u ly@tty1 -b -e`。
> ⚠️ Switching greeters can lock you out: make sure `ly@tty1` starts. If it breaks, use a TTY, `sudo systemctl disable ly@tty1`, then enable another greeter, or check `journalctl -u ly@tty1 -b -e`.

#### Step 1: 安装 ly / Install ly

| 操作 / Action | 说明 / Description |
| --- | --- |
| 📦 安装 ly / Install ly | `pacman -S ly`（同时生成 `/etc/ly/config.ini`）/ Installs `ly` and creates the config file |

#### Step 2: 配置并启用 / Configure & enable

| 操作 / Action | 说明 / Description |
| --- | --- |
| 🅰️ 生成艺术字 / Render art | 内置 5×7 点阵，每个点阵像素 = **2 格宽 × 1 格高**（字体放大后字符格是 16×32、比例仍为 1:2，2×1 格才是一个正方形像素）→ **106×7** 块字符 = 1696×224px。`Kami` 用 256 色号 **63**（#5F5FFF 亮蓝）、`Dream` 用 **206**（#FF5FD7 亮品红），gzip + JSON 写到 `/etc/ly/kamidream.dur`。注意 dur 里 `colorMap` 的维度是 **`[x][y]`**（和 `contents` 的 `[y][x]` 转置），写反会让 ly 越界 panic / Renders `KamiDream` at 106×7 cells with each dot 2 cells wide by 1 tall (cells are 1:2, so that is a square dot); `Kami` uses 256-colour 63 (#5F5FFF), `Dream` 206 (#FF5FD7). `colorMap` is `[x][y]` (transposed vs `contents`) — getting it wrong panics ly |
| ⚙️ 写入主题 / Write theme | 改 `/etc/ly/config.ini`：`animation = dur_file`、`dur_file_path = /etc/ly/kamidream.dur`、`dur_offset_alignment = topcenter`、`dur_y_offset` 按屏幕**现场计算**（见下）、`hide_version_string = true`（左上角的版本号会压住艺术字）、`full_color = true`（8 色模式下 256 色 dur 会被拒绝）、`clear_password = true`（密码错一次就清空输入框）、`blank_box = true`、`border_fg = 0x0087AFFF`（淡蓝边框）、`box_title = null`（艺术字已占位）、`clock = %H:%M`。**只改已存在的键** / Sets `animation = dur_file` + path, a **computed** `dur_y_offset`, hides the version string, forces `full_color`, clears the password field after a failed login, sets the blue border and the clock — **only existing keys** are touched |
| 🎨 字体 + 调色板 / Font & palette | 按主屏宽度放大控制台字体：≤2200px 保持默认（8x16）、≤3400px 放大 1 次（16x32）、更大放大 2 次；同时往 `/etc/ly/startup.sh` 写两段**带标记、幂等**的脚本：① 先 `setfont -16` 再 `setfont -d` N 次；② 用 `printf '\033]Pc…\033]Pd…' > /dev/tty` 把控制台调色板 **12 号（亮蓝）/ 13 号（亮品红）** 改成品牌色 `#87AFFF` / `#D75F87` / Scales the console font with the display width (≤2200px keeps 8x16, ≤3400px doubles once, larger twice) and writes two marked, idempotent blocks into `/etc/ly/startup.sh`: `setfont -16` then `setfont -d` N times, plus an OSC `P` palette write for slots 12/13 |
| 🧹 清理旧调节 / Drop old tweaks | 清掉早期两版留下的字体调节（`archinit-console-font.service` 关机复位单元、`systemd-vconsole-setup.service.d` 开机放大 drop-in）/ Removes the font tweaks left by the two earlier attempts (the shutdown reset unit and the boot-time vconsole drop-in) |
| 🔀 切换服务 / Switch service | 先 `disable` 其它登录器（lightdm / greetd / sddm / gdm），再 `systemctl enable ly@tty1`（失败会回滚）；随后检查 `display-manager.service` 软链，还指着旧登录器就删掉。顺带 `disable getty@tty1`，避免它和 ly 抢屏 / Disables rival DMs, enables `ly@tty1` (rolls back on failure), then drops a stale `display-manager.service` link; also disables `getty@tty1` |
| ✅ 校验 / Verify | 确认 `animation = dur_file`、`/etc/ly/kamidream.dur` 存在、`startup.sh` 里有调色板块且 `ly@tty1` 已启用 / Confirms the animation, the art file, the palette hook and the enabled login unit |

> ⚠️ TTY 只有 **16 色调色板**，ly 虽然按 24-bit 发色，内核会把 `38;2;r;g;b` 就近量化到最近的一格（日志里 `termbox2 set to 24-bit color output mode` 可确认 ly 一侧是对的）。所以艺术字故意用亮蓝 / 亮品红，让它在默认调色板和改写后的调色板里都稳定落到 12 / 13 号，再把这两格改成品牌色；直接写品牌色会被量化成 7 号浅灰（看起来发白）。
> ⚠️ A TTY has only a **16-colour palette**: ly does emit 24-bit colours, but the kernel quantises `38;2;r;g;b` to the nearest palette slot (the log line `termbox2 set to 24-bit color output mode` shows ly's side is fine). That's why the art uses bright blue / bright magenta — they land on slots 12/13 under both the default and the patched palette, and those two slots are then redefined to the brand colours. Using the brand colours directly quantises to slot 7 (light grey, i.e. "white").
>
> ⚠️ **控制台字体是被放大的**（`setfont -d`），所以艺术字和登录框都大一号。字体是 VT 的属性、会一直留到重启，所以：**开机日志小字、关机日志大字**。尝试过“关机复位字体”和“开机提前放大”，分别会导致“先大后小”和“开机的 initramfs 段依旧小字”，都不做；步骤会把那些遗留单元 / drop-in 清掉。如果你哪天真要开机也大，把 `FONT=` 写进 `/etc/vconsole.conf` 并装个 16×32 字体（如 `terminus-font` 的 `ter-v32n`）再 `mkinitcpio -P` 就行。
> ⚠️ **The console font is doubled** (`setfont -d`), so the art and the login box are one size bigger. The font belongs to the VT and sticks until reboot, hence **small boot logs, big shutdown logs**. A shutdown-time reset and a boot-time enlargement were both tried and dropped (the former made the font jump big→small, the latter left initramfs text small); the configure step deletes their leftovers. If you ever want big boot text, set `FONT=` in `/etc/vconsole.conf` to a real 16×32 font (e.g. `ter-v32n` from `terminus-font`) and run `mkinitcpio -P`.
>
> ⚠️ dur 文件的 `colorMap` 维度必须是 `[x][y]`（外层列、内层行），和 `contents` 的 `[y][x]` 相反；写反会让 ly 1.4.1 越界直接 core dump（日志停在 `screen resolution is ...` 之后）。怀疑时先在别的 tty 试：`sudo systemctl start ly@tty3` 再 `journalctl -u ly@tty3 -b -e`。
> ⚠️ In a `.dur` file `colorMap` must be `[x][y]` (outer columns, inner lines) — the transpose of `contents`; otherwise ly 1.4.1 reads out of bounds and core dumps. Test on another TTY first: `sudo systemctl start ly@tty3`, then `journalctl -u ly@tty3 -b -e`.
>
> 想换位置：`dur_offset_alignment`（`topcenter` / `center` / `bottomleft` …）+ `dur_x_offset` / `dur_y_offset`；不需要艺术字就设 `animation = none` 并把 `box_title` 设为文字。
> Move it with `dur_offset_alignment` and the offsets; drop the art with `animation = none` and set `box_title` instead.
>
> `dur_y_offset` 的算法：ly 把登录框垂直居中，框高 = `7 + 2 * margin_box_v`（默认 9），所以框顶 = `(屏幕行数 - 框高) / 2`，艺术字顶 = `(框顶 - 7) / 2 + 1`（`+1` 就是“上边缘与登录框之间、中间偏下一点”）。屏幕行数 = 物理高度 / 字符格高度（8×16 放大 N 次 → `16 * 2^N`）。例：2880×1800 放大 1 次 → 56 行，框顶 23，`dur_y_offset = 9`。
> How `dur_y_offset` is computed: ly centres the box vertically, box height is `7 + 2 * margin_box_v` (9 by default), so box top = `(rows - box height) / 2` and art top = `(box top - 7) / 2 + 1` (the `+1` is the "slightly below the middle of the gap" part). Rows = physical height / cell height (`16 * 2^N` after N font doublings). E.g. 2880×1800 with one doubling → 56 rows, box top 23, `dur_y_offset = 9`.

#### Step 3: 登录信息行 / Info Line Text

| 操作 / Action | 说明 / Description |
| --- | --- |
| ⌨️ 编辑文字 / Edit text | 单行输入框（预填当前 `initial_info_text`），`Enter` 保存、`Esc` 取消；**留空保存则恢复成主机名**（写回 `null`）/ Single-line prompt pre-filled with the current value; saving an empty string restores the hostname (`null`) |

> 密钥环不用额外配置：ly 自带的 `/etc/pam.d/ly` 已经包含 `pam_gnome_keyring`（auth + session `auto_start`）。
> No keyring step needed: ly's own PAM file already ships `pam_gnome_keyring`.

---

### 🔀 辅助工具 / Auxiliary Tools

> 对应 `archinit.py` 主菜单「辅助工具 / Auxiliary Tools」分类；实现见 [`ZClass/steps/backend.py`](ZClass/steps/backend.py)、[`ZClass/steps/patch/`](ZClass/steps/patch/)。
> Maps to the "Auxiliary Tools" category in `archinit.py`; implementation in [`ZClass/steps/backend.py`](ZClass/steps/backend.py) and [`ZClass/steps/patch/`](ZClass/steps/patch/)。

#### Step 1: 选择应用启动 / Pick App & Launch

> 一个步骤搞定：列出全部已安装应用（`.desktop`）用 ↑/↓ 选择；**列表里没有的应用也可以直接输入命令**，按 `Tab`（或无匹配时按 `Enter`）就当命令用。
> One step does it all: lists every installed app (`.desktop`) for ↑/↓ selection; **apps missing from the list can be typed in directly** and used as a command with `Tab` (or `Enter` when nothing matches).

| 操作 / Action                       | 说明 / Description |
| ----------------------------------- | ------------------ |
| 🔎 扫描范围 / Scan scope         | `/usr/share/applications`、`/usr/local/share/applications`、`~/.local/share/applications`（含子目录）；仅保留 `Type=Application` 且非 `NoDisplay=true` 的条目，去重后按名称排序 / Scans the standard `applications` dirs recursively, keeping only `Type=Application` entries with `NoDisplay` unset, deduplicated and sorted |
| 📋 列表界面 / List view          | 每项显示「名称 (可执行名)」，右上角显示 `已过滤/总数`，超出屏幕自动滚动 / Each row shows `Name (executable)` with a `filtered/total` counter and automatic scrolling |
| ↕️ 上下选择 / Move               | `↑`/`↓` 移动，`PgUp`/`PgDn` 每次翻 10 条，`Home`/`End` 到首尾 / `↑`/`↓` to move, `PgUp`/`PgDn` by 10, `Home`/`End` to jump |
| 🏷️ 输入过滤 / Type to filter   | 直接敲字实时过滤（匹配 `Name`、`Name[*]`、`GenericName` 与可执行名，如 `virt` → 「虚拟系统管理器」）；`Backspace` 删除过滤字符 / Type to filter live (matches `Name`, `Name[*]`, `GenericName`, executable); `Backspace` removes characters |
| ⌨️ 列表外的命令 / Command not in list | 输入后按 `Tab` 直接用该文字当命令；若过滤结果为空，直接按 `Enter` 也会当命令。解析失败时在该界面顶部显示黄色提示（不打印到终端），修改输入即自动清除 / Press `Tab` to use the typed text as a command; with no match, `Enter` does the same. A failed lookup shows a yellow notice at the top of the same screen (nothing printed to the terminal), cleared as soon as you edit the input |
| 🎯 选择平台 / Choose backend      | 与选择应用同一个光标列表：`↑`/`↓` 选中 `Wayland`（原生）或 `X11 (XWayland)`（兼容），`Enter` 确定；`Esc` **返回选应用**，再按 `Esc` 则退出步骤。默认高亮上次选过的平台 / Same cursor list: `↑`/`↓` between backends, `Enter` confirms; `Esc` **goes back to app picking**, `Esc` again leaves the step; the last used backend is pre-selected |
| 🚀 启动应用 / Launch             | 用对应的 `QT_QPA_PLATFORM`/`GDK_BACKEND`/`SDL_VIDEODRIVER`/`MOZ_ENABLE_WAYLAND`/`ELECTRON_OZONE_PLATFORM_HINT` 环境变量在后台启动（独立会话，不阻塞本工具）；结果显示在主界面底部状态行：`🚀 <平台> · <应用> (pid …) · <命令>` / Launch detached (own session, non-blocking) with the matching backend env vars; the result appears as a status line in the main view: `🚀 <backend> · <app> (pid …) · <command>` |
| 🧠 选择记忆 / Selection memory | 列表与平台选择都会记住上次的选择：按 `Esc` 返回后重新打开、或再次执行本步骤时，会高亮上次选中的应用（并恢复上次的过滤词）与上次选的平台 / Both lists remember the last choice: after `Esc` or when the step runs again, the previously picked app (and its filter word) and the previously picked backend are highlighted |
| ↩️ 取消行为 / Cancel behaviour  | 列表里 `q` 是**过滤字符**（不是取消键，与 fzf 一致），取消统一用 `Esc`；按 `Esc` 后步骤以「已取消」退出（底部状态行提示），不显示 `failed` / Inside the list `q` is a **filter character** (like fzf), so cancelling is always `Esc`; the step exits as "cancelled" (shown in the status line) rather than "failed" |

> 实现提示：选择器在 [`ZClass/picker.py`](ZClass/picker.py) 中实现，方向键转义序列（`\E[A` / `\EOA` 等）由自身解析，不依赖 terminfo，因此在 kitty、foot、xterm 等不同终端下行为一致；它**复用主界面窗口**（不嵌套 `initscr`/`endwin`），退出后方向键不会失效。`.desktop` 的 `Exec` 行会去掉 field code、剥掉 `env VAR=VAL` 前缀、非绝对路径用 `which` 解析，启动时传入完整 argv。
> Implementation note: the picker lives in [`ZClass/picker.py`](ZClass/picker.py) and decodes arrow-key escape sequences (`\E[A` / `\EOA`, etc.) itself instead of relying on terminfo, so it behaves the same in kitty, foot, xterm, etc. It **reuses the main window** (no nested `initscr`/`endwin`), so arrow keys keep working after it closes. `Exec` lines are sanitized (field codes removed, `env VAR=VAL` prefix stripped, non-absolute program resolved via `which`) and the full argv is launched.

#### Step 2: Timeshift 升级前快照与恢复 / Timeshift Pre-Upgrade & Restore

> 在 `yay -Syu` / `pacman -Syu` 升级前自动创建一次 Timeshift 快照；通过 pacman PreTransaction hook 实现，`AbortOnFail` 保证快照失败时不继续升级。
> Creates a Timeshift snapshot before `yay -Syu` / `pacman -Syu` upgrades via a pacman PreTransaction hook; `AbortOnFail` aborts the upgrade if the snapshot fails.
>
> ⚠️ **Btrfs 优先**：Btrfs 快照几乎瞬间完成；rsync 模式快照较慢，期间会阻塞 pacman/yay 升级。
> ⚠️ **Btrfs preferred**: Btrfs snapshots are instant; rsync-mode snapshots are slow and block pacman/yay.
>
> 首次使用前请先在 Timeshift 中配置好快照设备/模式（否则快照失败会因 `AbortOnFail` 中止升级）。
> Configure the snapshot device/mode in Timeshift first; otherwise a failed snapshot aborts the upgrade.

| 操作 / Action | 说明 / Description |
| --- | --- |
| 🔀 启用/停用/修改参数/恢复快照 / Enable / Disable / Configure / Restore | 光标列表选择：**启用**（安装 `timeshift`，Btrfs 模式下附带 `btrfs-progs`，写入配置/脚本/hook 并校验）、**停用**（删除 hook、脚本与配置，完全恢复原样）、**修改参数**（去重窗口 / 快照数量上限 / 备注前缀 / 快照标签）、**恢复快照**（见下）/ Choose Enable (installs `timeshift` + `btrfs-progs` on Btrfs, writes config/script/hook and verifies), Disable (removes hook, script and config), Configure (dedup window / max snapshots / comment prefix / tag), or Restore (below) |
| ♻️ 恢复快照 / Restore snapshot | 用 `timeshift --list` 列出已有快照，光标列表选择并二次确认后执行 `timeshift --restore --snapshot <name> --scripted --skip-grub`（自动附带当前根分区的 `--target`）；完成后提示立即重启。快照创建于 pacman PreTransaction 阶段，会带有当时的 `/var/lib/pacman/db.lck`，恢复后会在启动、恢复完成及每次 pacman 操作前确认无 pacman/yay/paru 进程后自动清理该残留锁 / Lists snapshots with `timeshift --list`, lets you pick and confirm, then runs restore with `--scripted --skip-grub` (auto `--target` for the current root device) and reminds you to reboot. Since the snapshot was taken inside pacman's PreTransaction, it contains `/var/lib/pacman/db.lck`; the stale lock is cleared on startup, after restore, and before pacman operations when no pacman/yay/paru process is running |
| 📝 生成文件 / Files | `/etc/archinit/timeshift-upgrade.conf`（配置）、`/usr/local/bin/archinit-timeshift-pre-upgrade`（快照脚本）、`/etc/pacman.d/hooks/00-timeshift-pre-upgrade.hook`（`PreTransaction` + `AbortOnFail`）/ config, script and hook |
| 🔁 去重 / Dedup | 脚本用 `flock` 防止并发，并用 `/run/archinit-timeshift-pre-upgrade.last` + 时间窗口（默认 30 分钟）避免 yay 多事务/重试在更新过程中重复快照 / `flock` plus a `/run` timestamp + window (default 30 min) prevents duplicate snapshots across yay's transactions / retries |
| 🗂️ 数量上限 / Max snapshots | 自动快照默认最多保留 **5** 个；创建第 6 个后，按备注前缀匹配到本工具创建的快照，自动删除最旧的一个。上限可在「修改参数」里调整，最小 3 个 / Keeps at most **5** automatic snapshots by default; after creating the 6th, the oldest snapshot matching the comment prefix is deleted. Configurable via Configure, minimum 3 |
| ⚙️ 可配置参数 / Configurable | `ENABLED`（1/0）、`DEDUP_WINDOW_MINUTES`（0 表示不去重）、`MAX_SNAPSHOTS`（默认 5，最小 3）、`SNAPSHOT_COMMENT`（自动追加时间）、`SNAPSHOT_TAG`（O/B/H/D/W/M）、`TIMESHIFT_BIN`、`TIMESHIFT_EXTRA_ARGS` / configurable via the config file |

#### Step 3: 软件包事务跟踪与卸载 / Package Transaction Tracking & Uninstall

> 解析 `/var/log/pacman.log` 的 `transaction started/installed/transaction completed`，并优先合并 ArchInit 自动跟踪账本 `/var/lib/archinit-pkgtrack/transactions.jsonl`；把每次 `pacman -S` / `yay -S` 新安装的包按事务列出，选中后可统一调用 `pacman -Rns` 卸载。
> Parses `/var/log/pacman.log` transactions and merges ArchInit's auto-tracking ledger at `/var/lib/archinit-pkgtrack/transactions.jsonl`; lists packages newly installed by each `pacman -S` / `yay -S` run and lets you remove them together via `pacman -Rns`.

| 操作 / Action | 说明 / Description |
| --- | --- |
| 🔔 自动跟踪 / Auto tracking | 可启用/停用 pacman pre/post hook：启用后每次 Install/Upgrade/Remove 事务前后对比 `pacman -Q` 与 `pacman -Qeq`，把新装/升级/移除/新显式安装的包写入 JSONL 账本（不依赖日志轮转）；停用只删 hook 与脚本，保留历史账本 / Toggle pacman pre/post hooks: snapshots `pacman -Q` and `pacman -Qeq` around every transaction and appends installed/upgraded/removed/explicit deltas to a JSONL ledger (independent of log rotation); disabling removes hooks/helper but keeps the ledger |
| 📋 选择事务 / Pick transactions | 光标列表按时间倒序（最新在前）显示 `#ID 时间 新装包数 命令`，输入可过滤（如 `kde` / `plasma`），空格多选，`Enter` 预览，`Esc` 取消 / Lists `#ID time installed-count command` newest first, supports live filtering, Space multi-select, Enter preview, Esc cancel |
| 🧾 查看卸载记录 / View removals | 选择「查看卸载记录」可单独浏览历史卸载事务（按时间倒序），再进入某个事务查看当时卸载的全部包；数据来自账本和 pacman.log 的 `removed` 记录 / Choose View Removal History to browse removal transactions newest first and inspect all packages removed by a transaction; data comes from the ledger and pacman.log `removed` entries |
| 🔍 卸载预览 / Preview | 先用 `pacman -Rns` 的等价检查预演，显示将卸载的新装包数量与含依赖的目标数量；可查看包列表再确认。被其他软件依赖的包会自动标记为保留（不强行删除）；全部被依赖时则拒绝并显示详情 / Shows counts before removal; packages required by other installed software are kept and shown while the rest are removed; refuses if nothing can be safely removed. You can inspect the package list before confirming |
| 🗑️ 卸载 / Remove | 确认后在任务面板中执行 `pacman -Rns --noconfirm -- <packages>`，卸载事务中新装且仍存在的包并清理不再需要的依赖；包含 `base` / `glibc` / `linux` / `systemd` 等关键包的事务会被拒绝 / Runs `pacman -Rns --noconfirm -- <packages>` in the task panel, removing newly installed packages from the selected transactions and unneeded dependencies; refuses transactions containing core packages like `base`/`glibc`/`linux`/`systemd` |
| 🧰 命令行工具 / CLI helper | 同一逻辑也提供独立脚本 [`ZClass/steps/patch/pacman_txn.py`](ZClass/steps/patch/pacman_txn.py)：`list` / `removed` / `show` / `remove --dry-run` / `remove`，适合脚本化或查看完整输出 / Same logic is also available as [`ZClass/steps/patch/pacman_txn.py`](ZClass/steps/patch/pacman_txn.py) with `list` / `removed` / `show` / `remove --dry-run` / `remove` |

> ⚠️ 不启用自动跟踪时只能读取 `/var/log/pacman.log` 中仍保留的记录；启用后账本可持续保留事务。仍不自动删除 `~/.config` 等用户配置；被其他显式安装的软件依赖的共享库不会被强制移除。
> ⚠️ Without auto-tracking only transactions still present in `/var/log/pacman.log` are shown; enabling tracking keeps transactions in the ledger. User configs under `~/.config` are still not deleted; shared libraries required by other explicitly installed software are protected.

#### Step 4: 隐藏依赖包启动项 / Hide Dependency Launcher Entries

> 只保留用户显式安装的应用：把由 `pacman` 依赖包提供的可见启动项写成用户级 `NoDisplay=true` 覆盖，不改系统文件，可随时停用恢复。
> Keep only explicitly installed apps visible: hides visible launchers provided by `pacman` dependency packages via user-level `NoDisplay=true` overrides; system files are untouched and this can be disabled at any time.

| 操作 / Action | 说明 / Description |
| --- | --- |
| 👁️ 启用隐藏 / Enable | 用 `pacman -Qdq` 获取依赖安装的包列表，扫描 `/usr/share/applications` 下可见的 `.desktop`；`pacman -Qoq` 输出按行解析，只有所有属主都是依赖包时才列为候选（避免把显式安装包的文件误隐藏）。确认前先弹出多选清单（默认全选，空格勾选/取消），再在 `~/.local/share/applications` 写入同名覆盖文件并加 `NoDisplay=true`（例如 `Qt V4L2 test` 对应的 `qv4l2.desktop`、`qvidcap.desktop`）。用户自己的覆盖文件和显式安装包的应用不动 / Lists dependency packages via `pacman -Qdq`, scans visible desktop entries under `/usr/share/applications`, parses all `pacman -Qoq` owner lines (hides only when every owner is a dependency), then shows a multi-select checklist (all checked by default, Space toggles) before writing user-level overrides with `NoDisplay=true` |
| ↩️ 停用 / Disable | 删除 ArchInit 创建的带标记覆盖文件，刷新桌面数据库，恢复原样 / Removes only ArchInit-marked override files, refreshes the desktop database and restores the previous state |
| 📁 生效 / Apply | 启动器/桌面环境缓存可能延迟，重启启动器或重新登录后生效 / Restart the launcher or re-login if it caches entries |

#### Step 5: UU 加速器安装 / UU Accelerator Install

> 先在手机上安装 UU 加速器主机版，在 SteamDeck 上运行本步骤，再按手机 App 里的 SteamDeck 指引完成配置。
> Install the UU Accelerator console version on your phone first, run this step on the SteamDeck, then follow the in-app SteamDeck guide.

| 操作 / Action | 说明 / Description |
| --- | --- |
| 📁 创建 /home/deck 并授权 / Create & chown | 创建 `/home/deck` 并设置当前用户为所有者 / Create `/home/deck` and chown it to the current user |
| 📥 下载并执行官方脚本 / Run installer | 在独立 pty 中运行 `curl -s uudeck.com \| sudo bash`（会临时把终端交还给它）。最后一步是手机扫码，脚本退出码不能可靠反映安装结果，因此任务面板按已执行展示，状态行提示用户以扫码/脚本提示为准 / Runs the official installer in a dedicated pty (temporarily hands the terminal back). The last step is a QR scan, so exit status is not a reliable success signal; the step is shown as executed and the status line asks you to confirm via the QR flow |

> ⚠️ 最后一步需要在手机端扫码，**安装是否成功以手机 App / 脚本提示为准**，脚本退出码非 0 不代表安装失败。
> ⚠️ The final step requires scanning a QR code on your phone; **confirm success via the phone app / installer output** — a non-zero exit code does not necessarily mean failure.

---

### 💻 编程初始化 / Coding Setup

> 对应 `archinit.py` 左侧分类栏「编程初始化 / Coding Setup」分类；实现见 [`ZClass/steps/coding/`](ZClass/steps/coding/)。
> Maps to the "Coding Setup" category in `archinit.py`'s left sidebar; implementation in [`ZClass/steps/coding/`](ZClass/steps/coding/).

#### Step 1: 初始化 Git / Initialize Git

| 操作 / Action | 说明 / Description |
| --- | --- |
| ⌨️ 输入用户名 / Git user.name | 弹出单行输入框，预填当前 `git config --global user.name`；`Enter` 保存、`Esc` 取消 / Single-line prompt pre-filled with the current `git config --global user.name`; `Enter` saves, `Esc` cancels |
| ⌨️ 输入邮箱 / Git user.email | 预填当前 `git config --global user.email`，同时作为 SSH 公钥注释 / Pre-filled with the current `git config --global user.email`, also used as the SSH key comment |
| ⚙️ 写入 Git 配置 / Write Git config | 执行 `git config --global user.name/user.email` 并读回校验 / Runs `git config --global user.name/user.email` and verifies |
| 🔑 生成 SSH 密钥 / Generate SSH key | 运行 `ssh-keygen -q -t ed25519 -f ~/.ssh/id_ed25519 -N ''`，生成无口令的 ed25519 私钥与 `~/.ssh/id_ed25519.pub`；若 `~/.ssh/id_ed25519` 已存在则跳过不覆盖 / Generates an empty-passphrase ed25519 key pair; skips without overwriting if `~/.ssh/id_ed25519` already exists |
| ✅ 完成提示 / Completion | 状态行显示用户名、邮箱和密钥路径；公钥可用 `cat ~/.ssh/id_ed25519.pub` 查看并添加到 GitHub / Status line shows user, email and key path; view the public key with `cat ~/.ssh/id_ed25519.pub` and add it to GitHub |

#### Step 2: 串口权限（uucp 组）/ Serial Port Access (uucp)

> **现象**：普通用户打开 `/dev/ttyUSB0`、`/dev/ttyACM0` 报 `Permission denied`，`sudo` 下才正常；`ls -l /dev/ttyUSB0` 显示属组为 `uucp`、权限 `crw-rw----`。
> **Symptom**: Opening `/dev/ttyUSB0` / `/dev/ttyACM0` as a normal user fails with `Permission denied`; `ls -l` shows group `uucp` and mode `crw-rw----`.
>
> **原因**：Arch Linux 的 udev 默认把串口节点交给 `uucp` 组（Debian/Ubuntu 系是 `dialout`），当前用户不在该组里就只剩 owner/other 权限位可用。
> **Cause**: udev on Arch assigns serial devices to the `uucp` group (Debian/Ubuntu use `dialout`); without membership only the owner/other permission bits apply.

| 操作 / Action | 说明 / Description |
| --- | --- |
| 🔀 选择操作 / Choose action | 光标列表中选择「开启串口权限 / Enable」或「关闭串口权限 / Disable」，`Enter` 确认、`Esc` 取消；标题下显示当前是否已在 `uucp` 组 / Pick Enable or Disable in the cursor list; `Enter` confirms, `Esc` cancels; the current uucp membership is shown in the subtitle |
| ✅ 开启 / Enable | `sudo usermod -aG uucp <user>`，将当前用户加入 `uucp` 组并校验 / Adds the current user to `uucp` and verifies |
| ⛔ 关闭 / Disable | `sudo gpasswd -d <user> uucp`，将当前用户移出 `uucp` 组并校验 / Removes the current user from `uucp` and verifies |
| ✅ 完成提示 / Completion | 提示重新登录（或重启）后生效；已在该组时重复开启或重复关闭均安全（幂等）/ Reminds you to re-login (or reboot); repeating enable/disable is idempotent |

#### Step 3: STM32CubeMX 窗口修复（AWT）/ STM32CubeMX AWT Fix

> **现象**：打开 STM32CubeMX 6.x，顶层窗口被合成器正常拉伸，但 Java Swing 内容面板仍保持约 1430x780 的初始尺寸——小窗口里 UI 被裁掉一部分，大窗口里留下大片空白。
> **Symptom**: Opening STM32CubeMX 6.x resizes the toplevel window, but the Java Swing content pane keeps its initial size (~1430x780): clipped UI in small windows, large blank margins in big ones.
>
> **原因**：6.x 是 Java Swing/AWT 应用，AWT 默认假定窗口管理器会 reparent 顶层窗口。niri、sway 这类非 reparenting 合成器不这么做，内容面板就不会跟随窗口尺寸变化。
> **Cause**: STM32CubeMX 6.x is a Java Swing/AWT app; AWT assumes a reparenting WM. Non-reparenting compositors such as niri/sway don't reparent toplevels, so the content pane doesn't follow window resizes.

| 操作 / Action | 说明 / Description |
| --- | --- |
| 🔀 选择操作 / Choose action | 光标列表选择「启用修复 / Enable」或「停用修复 / Disable」，`Enter` 确认、`Esc` 取消；标题下显示当前是否已启用 / Pick Enable or Disable; `Enter` confirms, `Esc` cancels; current state is shown in the subtitle |
| 🧩 启用：安装 wrapper / Enable: install wrapper | 写入 `~/.local/bin/stm32cubemx`（`0755`）：export `_JAVA_AWT_WM_NONREPARENTING=1` 后 `exec` 绝对路径 `/usr/bin/stm32cubemx`（可用 `STM32CUBEMX_BIN` 覆盖），不会递归 / Writes a launcher that exports `_JAVA_AWT_WM_NONREPARENTING=1` then execs the absolute backend path (no recursion) |
| 🖥️ 启用：安装 desktop 覆盖 / Enable: install desktop override | 写入 `~/.local/share/applications/stm32cubemx.desktop`（与包内 `/usr/share/applications/stm32cubemx.desktop` 同 file ID，用户级优先），`Exec` 指向 wrapper，启动器启动也带修复；包升级不会冲掉用户级覆盖 / User-level desktop entry with the same file ID, `Exec` pointing to the wrapper; survives package upgrades |
| ✅ 启停校验 / Verify | 启用后校验变量注入与 desktop 指向 wrapper；停用时删除 wrapper 和 desktop 覆盖、清理 desktop 缓存及空目录，并确认无残留，完全恢复原样 / On enable verifies env injection and desktop Exec; on disable removes both files plus desktop caches/empty dirs and verifies nothing remains |

> 需要先安装 `stm32cubemx` 包；重新打开启动器（Dux Shell/Quickshell 等）或重新登录后生效。改过 wrapper 后重新执行本步骤即可覆盖更新。
> Requires the `stm32cubemx` package; restart the launcher or re-login to apply. Re-run the step to update the wrapper.

**卸载 / 恢复 / Uninstall**:

```bash
rm -f ~/.local/bin/stm32cubemx ~/.local/share/applications/stm32cubemx.desktop
update-desktop-database ~/.local/share/applications 2>/dev/null || true
```

> 只想回到原始行为：`sudo pacman -S stm32cubemx` 重铺上游 desktop（`Exec=stm32cubemx %F`），并确保没有任何地方（`/etc/environment`、`~/.config/environment.d/`、shell rc）导出 `_JAVA_AWT_WM_NONREPARENTING`。
> To restore upstream behaviour, reinstall the package and make sure `_JAVA_AWT_WM_NONREPARENTING` is not exported anywhere.

> ⚠️ **坑 / Notes**：
> - 卸载 `stm32cubemx` 用 `sudo pacman -Rns stm32cubemx`，**不要**跑 `/opt/stm32cubemx/Uninstaller/uninstall.sh`，否则包数据库里会残留上万条文件记录。
>   Remove the package with `sudo pacman -Rns stm32cubemx`; do not run `/opt/stm32cubemx/Uninstaller/uninstall.sh` or thousands of stale file records remain in the package database.
> - 让它以浮窗打开属于另一件事：niri 的 `window-rule` 匹配 `app-id="com-st-microxplorer-maingui-STM32CubeMX"` 配 `open-floating true`，与该 AWT 变量无关。
>   Floating by default is a separate niri `window-rule` (`app-id="com-st-microxplorer-maingui-STM32CubeMX"`, `open-floating true`), unrelated to this variable.

#### Step 4: ST-LINK 探针权限（udev）/ ST-LINK Probe Access (udev)

> **现象**：`lsusb` 能看到 ST-LINK（`0483:3748`、`0483:374b`、`0483:3752` 等），但 OpenOCD / pyOCD / VS Code 的 Cortex-Debug 一连探针就失败，报 `LIBUSB_ERROR_ACCESS` 或 `unable to open device`；只有 `sudo` 跑才正常。
> **Symptom**: `lsusb` sees the ST-LINK (`0483:3748`, `0483:374b`, `0483:3752`, ...), but OpenOCD / pyOCD / Cortex-Debug fail with `LIBUSB_ERROR_ACCESS` or `unable to open device`; only `sudo` works.
>
> **原因**：ST-LINK 需要 udev 规则给设备 `0660` 权限并绑定到某个组。ST 官方规则假定 `plugdev` 组，而 Arch Linux 没有这个组，等价的组是 `uucp`；同时保留 systemd 的 `uaccess` ACL，这样即使不加组也能用。
> **Cause**: ST-LINK needs a udev rule granting `0660` and a group. ST's upstream rules assume `plugdev`, which Arch doesn't have; Arch's equivalent is `uucp`. Keeping systemd's `uaccess` ACL also lets it work without group membership.

| 操作 / Action | 说明 / Description |
| --- | --- |
| 🔀 选择操作 / Choose action | 光标列表选择「启用规则 / Enable」或「停用并删除规则 / Disable」，`Enter` 确认、`Esc` 取消；标题下显示当前状态 / Pick Enable or Disable; `Enter` confirms, `Esc` cancels; current state is shown in the subtitle |
| 📝 启用：写入规则 / Enable: write rules | 写入 `/etc/udev/rules.d/99-stlink.rules`（规则取自 ST 的 `stlink-udev-rules 1.0.3-3` 包），覆盖 V1 / V2 / V2-1 / V3 各 PID（`0483:3744/3748/374b/3752/374d/374e/374f/3753/3754/3755/3757`），`MODE="660"`、`GROUP="uucp"`、`TAG+="uaccess"`、`ENV{ID_MM_DEVICE_IGNORE}="1"` / Writes the ST-LINK udev rules for all listed PIDs with `uucp` group, `uaccess` ACL and ModemManager ignore |
| 🔄 启用/停用：重载规则 / Reload udev | 启用写入后、停用 `rm -f /etc/udev/rules.d/99-stlink.rules` 后均执行 `udevadm control --reload-rules` 和 `udevadm trigger --action=change --subsystem-match=usb`，并确认规则文件已删除 / Both enable and disable reload rules and trigger USB events; disable removes the rule file and verifies it is gone |
| ✅ 完成提示 / Completion | 启用或停用后提示重新插拔 ST-LINK 并重新开始调试；停用后完全恢复原样 / Reminds you to replug the probe; disable restores the original state |

> **验证**：重插探针后，`ls -l /dev/bus/usb/*/` 里对应节点的属组应为 `uucp`、权限 `crw-rw----`，且 `getfacl` 能看到 `user:<你的用户名>:rw-` 的 uaccess ACL。若仍失败，确认用户无需加入 `uucp`（ACL 已覆盖当前登录会话），并检查是否被 `ModemManager` 抢占（规则里的 `ENV{ID_MM_DEVICE_IGNORE}="1"` 正是为此）。
> **Verify**: After replugging, the node under `/dev/bus/usb/*/` should be group `uucp` with mode `crw-rw----`, and `getfacl` should show a `user:<you>:rw-` uaccess ACL. If it still fails, note that joining `uucp` is not required (the ACL covers the active session), and check whether `ModemManager` grabbed the device (the `ID_MM_DEVICE_IGNORE` rule handles that).

#### Step 5: PlatformIO udev 规则（含 Pico）/ PlatformIO udev Rules (incl. Pico)

> **现象**：串口连不上单片机，普通用户访问开发板的 USB 串口/调试接口失败。
> **Symptom**: Serial connection to the board fails; a normal user cannot access the USB serial/debug interface.

| 操作 / Action | 说明 / Description |
| --- | --- |
| 🔀 选择操作 / Choose action | 光标列表选择「启用规则 / Enable」或「停用并删除规则 / Disable」，`Enter` 确认、`Esc` 取消；标题下显示当前状态 / Pick Enable or Disable; `Enter` confirms, `Esc` cancels; current state is shown in the subtitle |
| 📥 启用：下载并写入 / Enable: download & write | 从 PlatformIO 官方仓库下载 `99-platformio-udev.rules` 写入 `/etc/udev/rules.d/99-platformio-udev.rules`（`curl -fsSL https://raw.githubusercontent.com/platformio/platformio-core/develop/platformio/assets/system/99-platformio-udev.rules \| sudo tee /etc/udev/rules.d/99-platformio-udev.rules`），并校验包含 Raspberry Pi Pico 的 `2e8a` 规则 / Downloads the PlatformIO udev rules and writes them, verifying the Raspberry Pi Pico (`2e8a`) entry |
| 🔄 启用/停用：重新加载规则 / Reload udev | 启用写入后、停用 `rm -f /etc/udev/rules.d/99-platformio-udev.rules` 后均执行 `sudo udevadm control --reload-rules` 和 `sudo udevadm trigger`，并确认规则文件已删除 / Both enable and disable reload rules and trigger udev; disable removes the rule file and verifies it is gone |
| ✅ 完成提示 / Completion | 启用或停用后提示重新插拔开发板；停用后完全恢复原样 / Reminds you to replug the board; disable restores the original state |

> 规则涵盖 Raspberry Pi Pico（`2e8a`）、CH340/CH343/CH9102、CP210x、FTDI、Arduino、ESP32 等常见开发板与探针，统一给 `MODE="0666"` 并设置 `ID_MM_DEVICE_IGNORE="1"` 防止 ModemManager 抢占。
> The rules cover Raspberry Pi Pico (`2e8a`), CH340/CH343/CH9102, CP210x, FTDI, Arduino, ESP32 and more, granting `MODE="0666"` and ignoring ModemManager.

---

### 🛠️ 救援模式 / Rescue Mode

> 对应 `archinit.py` 主菜单「救援模式 / Rescue Mode」分类；实现见 [`ZClass/steps/rescue/`](ZClass/steps/rescue/)。
> Maps to the "Rescue Mode" category in `archinit.py`; implementation in [`ZClass/steps/rescue/`](ZClass/steps/rescue/).
>
> ⚠️ 救援操作会修改系统配置或引导，请先确认当前环境、挂载点和目标分区；恢复快照后建议立即重启。
> ⚠️ Rescue actions modify system files or boot configuration — verify the environment, mounts and target first; reboot after restoring a snapshot.
>
> 🧱 若系统已无法引导，请从 Arch Live USB 启动并先挂载目标系统：`mount /dev/nvme0n1p2 /mnt`、`mount /dev/nvme0n1p1 /mnt/boot`，然后使用「离线更新引导」；重新生成 initramfs、在线更新引导、离线更新引导都会二次确认且默认选中「否 / No」。
> 🧱 If the system cannot boot, start from an Arch Live USB, mount the target as above, then use Offline Update Bootloader; initramfs regeneration and both bootloader update steps require an explicit confirmation (default No).

| 步骤 / Step | 操作 / Action | 说明 / Description |
| --- | --- | --- |
| Step 1 | 🧹 清理 pacman 锁 / Clear Pacman Lock | 检查 `/var/lib/pacman/db.lck`，确认没有 pacman/yay/paru 正在运行且未被 `fuser` 占用后删除残留锁文件并校验 / Checks `/var/lib/pacman/db.lck`, ensures no pacman/yay/paru is running and the lock is not held, then removes the stale lock and verifies |
| Step 2 | 🌐 刷新镜像源 / Refresh Mirrors | 备份当前 `/etc/pacman.d/mirrorlist` 到 `/etc/pacman.d/mirrorlist.archinit.bak`，用 `reflector --country China ...` 或内置中国镜像（cernet / tuna / ustc / aliyun）重写 mirrorlist，并执行 `pacman -Sy` 同步数据库 / Backs up the current mirrorlist, rewrites it with reflector or built-in China mirrors, then runs `pacman -Sy` |
| Step 3 | 🔑 重建密钥环 / Rebuild Keyring | 执行 `pacman-key --init`、`pacman-key --populate archlinux`（若存在 archlinuxcn keyring 也一并导入）、更新 `archlinux-keyring` 包并校验 / Runs `pacman-key --init`, `--populate archlinux` (plus archlinuxcn if present), updates the `archlinux-keyring` package and verifies |
| Step 4 | 🧱 重新生成 initramfs / Regenerate Initramfs | 执行前弹出二次确认（默认「否 / No」）；确认后检查 `mkinitcpio` 与 `/etc/mkinitcpio.conf`，运行 `mkinitcpio -P` 并确认 `/boot/initramfs-*.img` 或 UKI 镜像存在 / Shows a confirmation dialog defaulting to No; then checks mkinitcpio config, runs `mkinitcpio -P` and verifies initramfs/UKI images |
| Step 5 | 🚀 更新引导 / Update Bootloader | 执行前二次确认（默认「否 / No」）；自动检测 GRUB（`grub-mkconfig -o /boot/grub/grub.cfg`）或 systemd-boot（`bootctl update`）并校验引导文件 / Confirmation defaults to No; detects GRUB or systemd-boot and updates its configuration |
| Step 6 | 🥾 离线更新引导（Live / arch-chroot）/ Update Bootloader Offline | 在 Arch Live USB 等离线环境中运行：要求目标根已挂载到 `/mnt`（独立 `/boot` 也需挂载到 `/mnt/boot`），二次确认（默认「否 / No」）后在 `arch-chroot /mnt` 中更新 GRUB 或 systemd-boot 并校验目标引导文件 / Run from an Arch Live environment: requires target root mounted at `/mnt` (and `/mnt/boot` if separate), shows a No-default confirmation, then updates GRUB or systemd-boot via `arch-chroot /mnt` and verifies target files |
| Step 7 | ♻️ 恢复 Timeshift 快照 / Restore Timeshift Snapshot | 复用 Timeshift 快照恢复流程：选择快照、二次确认后执行 `timeshift --restore --scripted --skip-grub`（自动附带根分区 `--target`），完成后清理恢复带回的 pacman 锁并提示重启 / Reuses the Timeshift restore flow: choose a snapshot, confirm, run `timeshift --restore --scripted --skip-grub` (with root `--target`), clear the restored pacman lock and prompt for reboot |

---

### 🔄 更新 ArchInit / Update ArchInit

> 对应 `archinit.py` 左侧分类栏「更新 ArchInit / Update ArchInit」分类；实现见 [`ZClass/steps/patch/`](ZClass/steps/patch/)。
> Maps to the "Update ArchInit" category in `archinit.py`'s left sidebar; implementation in [`ZClass/steps/patch/`](ZClass/steps/patch/).

#### Step 1: 更新 ArchInit / Update ArchInit

> 直接在本目录 `git pull` 更新脚本本体，不用每次删掉文件夹重新克隆。
> Updates ArchInit in place with `git pull` — no need to delete the folder and re-clone every time.

| 操作 / Action | 说明 / Description |
| --- | --- |
| 📂 检查 git 仓库 / Check repo | 确认已安装 `git`，且脚本目录是 git 仓库（`<ROOT_DIR>/.git` 存在）；不是用 zip 解压的目录 / Checks that `git` is installed and the directory is a git checkout |
| ⬇️ 拉取更新 / Pull | `git -C <ROOT_DIR> pull --ff-only --autostash`：`--ff-only` 只接受快进合并（历史冲突时宁可失败也不乱合），`--autostash` 先暂存本地未提交改动、拉完再弹回去 / Fast-forward-only pull with autostash of uncommitted local changes |
| ✅ 结果 / Result | 成功后在状态行显示最新提交（`hash subject`），并提示**重开脚本**生效（当前进程跑的还是旧代码）/ Shows the latest commit and reminds you to restart the script (the running process still holds old code) |

> 不想用这一步也可以手动 `cd` 到脚本目录执行 `git pull`；本地修改冲突或无网络时会失败，处理后重试即可。
> You can also `cd` into the repo and run `git pull` by hand; conflicts or no network will make it fail — resolve and retry.

---

## 🔧 自定义与扩展 / Customization

- **选择步骤 / Choose steps**：[`archinit.py`](archinit.py) 提供统一交互式菜单（`curses`）：主菜单选择 9 大分类，分类内用 ↑/↓ 选择步骤，Enter 执行，q/Esc 返回 / [`archinit.py`](archinit.py) provides a unified interactive menu (`curses`): pick one of 9 categories from the main menu, then use ↑/↓ to select a step, Enter to execute, q/Esc to go back.
- **自动配置 / Automated edits**：所有配置修改（locale、pacman.conf、mkinitcpio.conf、.zshrc 等）均由脚本自动完成（`sed` 或 Python 直接读写文件），无需手动编辑 / All configuration changes (locale, pacman.conf, mkinitcpio.conf, .zshrc, etc.) are applied automatically (`sed` or direct file I/O in Python) — no manual editing required.
- **添加自己的包 / Add your own packages**：步骤现在以「任务面板」形式执行，改 `ZClass/steps/` 里对应任务的 `Shell.pacman("…")` 包列表即可（如 `basic.py`、`gpu.py`）；新增的每条任务写成 `(显示名称, callable)`，callable 返回 `True/False` 或 `(bool, 失败原因)` / Steps run as a **task panel**: edit the `Shell.pacman("…")` lists inside the tasks under `ZClass/steps/` (e.g. `basic.py`, `gpu.py`). Each task is `(label, callable)` where the callable returns `True/False` or `(bool, reason)`.

---

## ❓ 常见问题 / FAQ

### Q：运行脚本后需要做什么？/ What should I do after running?

1. **重新登录或重启系统**，使组权限（libvirt）和 shell 更改生效 / **Re-login or reboot** for group changes (libvirt) and shell changes to take effect.
2. 运行 `fastfetch` 查看系统信息，确认环境正常 / Run `fastfetch` to verify the environment.
3. 若配置了 fcitx5，在桌面环境中添加输入法并启用 Rime / If fcitx5 was configured, add the input method and enable Rime.

### Q：原先的修补工具去哪里了？/ Where did the old Patch Tools category go?

「修补工具 / Patch Tools」分类已从脚本中移除，其中 UU 加速器已回到「辅助工具 / Auxiliary Tools」的 Step 3，其余操作改为按需手动执行。
The "Patch Tools" category has been removed from the script; UU Accelerator is back as Step 3 of "Auxiliary Tools", and the rest are manual commands below.

**XDG 用户目录转英文 / Migrate XDG dirs to English**

```bash
sudo pacman -S --needed xdg-user-dirs
cp -a ~/.config/user-dirs.dirs ~/.config/user-dirs.dirs.bak.$(date +%s) 2>/dev/null || true
mkdir -p ~/{Desktop,Downloads,Templates,Public,Documents,Music,Pictures,Videos,Projects}
cat > ~/.config/user-dirs.dirs <<'EOF'
XDG_DESKTOP_DIR="$HOME/Desktop"
XDG_DOWNLOAD_DIR="$HOME/Downloads"
XDG_TEMPLATES_DIR="$HOME/Templates"
XDG_PUBLICSHARE_DIR="$HOME/Public"
XDG_DOCUMENTS_DIR="$HOME/Documents"
XDG_MUSIC_DIR="$HOME/Music"
XDG_PICTURES_DIR="$HOME/Pictures"
XDG_VIDEOS_DIR="$HOME/Videos"
XDG_PROJECTS_DIR="$HOME/Projects"
EOF
xdg-user-dirs-update
```

> 如果之前是中文目录（桌面、下载等），先把里面的文件移到对应的英文目录再执行。
> If the old directories had Chinese names, move their contents into the matching English directories first.

**Fcitx5 输入法环境变量 / Fcitx5 IM env vars**

```bash
mkdir -p ~/.config/environment.d
[ -f ~/.config/environment.d/fcitx.conf ] && cp -a ~/.config/environment.d/fcitx.conf{,.bak.$(date +%s)}
cat > ~/.config/environment.d/fcitx.conf <<'EOF'
# Fcitx5 input method environment variables
XMODIFIERS=@im=fcitx5
#GTK_IM_MODULE=fcitx5
QT_IM_MODULE=fcitx5
SDL_IM_MODULE=fcitx5
EOF
```

> 重新登录后生效 / Re-login to apply.

**卸除 LightDM / Remove LightDM**

> 先确认已有其它登录管理器（如已启用 `ly@tty1`），否则删掉后没有登录器。
> Make sure another greeter (e.g. `ly@tty1`) is enabled first.

```bash
sudo systemctl disable lightdm 2>/dev/null || true
pkgs=$(pacman -Qq lightdm lightdm-gtk-greeter lightdm-webkit2-greeter 2>/dev/null)
[ -n "$pkgs" ] && sudo pacman -Rns --noconfirm $pkgs
sudo rm -rf /usr/share/lightdm-webkit /usr/local/share/lightdm-webkit /etc/lightdm
```

**只保留 ly / Keep ly only**

> 先确认 `ly@tty1` 已启用（`systemctl is-enabled ly@tty1`），否则不要执行。
> Make sure `ly@tty1` is enabled first.

```bash
for u in lightdm greetd sddm gdm; do sudo systemctl disable "$u" 2>/dev/null || true; done
sudo rm -f /etc/systemd/system/display-manager.service
sudo systemctl daemon-reload
pkgs=$(pacman -Qq lightdm lightdm-gtk-greeter lightdm-webkit2-greeter greetd greetd-regreet cage sddm gdm 2>/dev/null)
[ -n "$pkgs" ] && sudo pacman -Rns --noconfirm $pkgs
sudo rm -rf /etc/lightdm /etc/greetd /var/log/lightdm /var/log/greetd
id -u greeter >/dev/null 2>&1 && sudo userdel greeter
sudo rm -f /var/spool/mail/greeter
```

> ⚠️ `greeter` 账号的 home 是 `/`，只能 `userdel greeter`，不能加 `-r`。
> ⚠️ The `greeter` account's home is `/`, so use plain `userdel greeter`, never `userdel -r`.

**登录失败锁定 / faillock limits**

```bash
sudo faillock --reset --user "$(id -un)"
sudo cp -an /etc/security/faillock.conf /etc/security/faillock.conf.archinit.bak
sudo tee /etc/security/faillock.conf >/dev/null <<'EOF'
# Managed by ArchInit — 放宽登录失败锁定 / relaxed login failure lockout
# 原默认：deny = 3, unlock_time = 600
deny = 5
unlock_time = 120
fail_interval = 900
EOF
```

> 想恢复默认就把备份拷回去：`sudo cp /etc/security/faillock.conf.archinit.bak /etc/security/faillock.conf`。
> Restore the backup to revert.

### Q：Kitty 字体不对 / 想换字体？/ Kitty font looks wrong or you want another one?

本工具会直接装 `ttf-jetbrains-mono-nerd` 并把 `font_family JetBrainsMono Nerd Font Mono` 写进 `~/.config/kitty/kitty.conf`（不再用 `kitten choose-fonts`，那个全屏界面在 TTY 里会卡死）。换字体直接改 `kitty.conf` 的 `font_family` 即可，重启 Kitty 生效。
This tool installs `ttf-jetbrains-mono-nerd` and writes `font_family JetBrainsMono Nerd Font Mono` into `~/.config/kitty/kitty.conf` (the old interactive `kitten choose-fonts` hung on a plain TTY and was dropped). To change it, edit `font_family` and restart Kitty.

### Q：NVIDIA 驱动安装后黑屏？/ Black screen after NVIDIA driver install?

检查 `/etc/mkinitcpio.conf` 中的 `MODULES` 配置是否正确，重新运行 `sudo mkinitcpio -P` 并重启。
Check the `MODULES` line in `/etc/mkinitcpio.conf`, then run `sudo mkinitcpio -P` and reboot.

### Q：编译 NVIDIA 驱动 / mkinitcpio 时出现内核头文件报错？/ Kernel header error when compiling NVIDIA driver or running mkinitcpio?

脚本会自动检测常见内核（`linux` / `linux-lts` / `linux-zen` / `linux-hardened` / `linux-rt` / `linux-rt-lts`）并安装对应 headers。如果安装了自定义/AUR 内核或仍缺少 headers，`mkinitcpio -P` 会为**所有**已安装的内核生成 initramfs，缺少头文件会导致编译报错。

The script auto-detects common kernels (`linux` / `linux-lts` / `linux-zen` / `linux-hardened` / `linux-rt` / `linux-rt-lts`) and installs matching headers. If you use a custom/AUR kernel or headers are still missing, `mkinitcpio -P` builds initramfs for **all** installed kernels and missing headers cause compilation errors.

- **解决办法 / Fix**：
  1. 手动安装缺失的内核头文件（例如 `sudo pacman -S linux-lts-headers` 或 `linux-zen-headers`）
  2. 重新运行 [`archinit.py`](archinit.py) 的「显卡驱动安装 / GPU Drivers」分类 **Step 1**（NVIDIA 显卡驱动）
  3. 重启系统

- **Fix**:
  1. Install the missing kernel headers manually (e.g. `sudo pacman -S linux-lts-headers` or `linux-zen-headers`)
  2. Re-run **Step 1** of the "GPU Drivers" category in [`archinit.py`](archinit.py) (NVIDIA driver step)
  3. Reboot

### Q：locales 未生效？/ Locales not working?

请确保 `/etc/locale.gen` 中 `zh_CN.UTF-8` 已取消注释，并手动运行：
Ensure `zh_CN.UTF-8` is uncommented in `/etc/locale.gen`, then manually run:

```bash
sudo locale-gen
sudo localectl set-locale LANG=zh_CN.UTF-8
```

---

### Q：如何自定义 Starship 提示符？/ How to customize Starship prompt?

Starship 使用 TOML 配置文件 `~/.config/starship.toml`。你可以从预设配置开始：

```bash
mkdir -p ~/.config
starship preset tokyo-night -o ~/.config/starship.toml
```

常用预设：`tokyo-night`、`pastel-powerline`、`gruvbox-rainbow`。完整列表见 [Starship Presets](https://starship.rs/presets/)。

你也可以手动编辑配置文件，参考 [Starship 配置文档](https://starship.rs/config/)。

---

## 📝 许可证 / License

本项目仅供学习和个人使用。造成的损失概不负责
This project is for personal and educational use. We are not responsible for any losses incurred.

---

## 🙏 致谢 / Credits

- [Niri](https://github.com/YaLTeR/niri) — 滚动式平铺窗口管理器 / Scrolling tiling Wayland compositor
- [Antidote](https://github.com/mattmc3/antidote) — Zsh 插件管理器 / Zsh plugin manager
- [Starship](https://starship.rs) — 跨 Shell 提示符 / Cross-shell prompt
- [Kitty](https://sw.kovidgoyal.net/kitty/) — GPU 加速终端 / GPU-accelerated terminal emulator
- [LightDM](https://github.com/canonical/lightdm) — 显示管理器 / Display manager
