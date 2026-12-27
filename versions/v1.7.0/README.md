<div align="center">
  <img src="assets/ZeroAutoTagger_512.png" width="132" alt="Zero Auto Tagger 音乐图标（带 zero auto TAGGER 小字）">
  <h1>Zero Auto Tagger 音乐元数据工坊</h1>
  <p><strong>Zero · 全自动音乐元数据刮削与标签编辑工具</strong></p>
  <p>
    <img alt="平台" src="https://img.shields.io/badge/平台-Windows%2010%2F11%20x64-2f6f9f">
    <img alt="版本" src="https://img.shields.io/badge/版本-v1.7.0-1f7a3b">
    <img alt="协议" src="https://img.shields.io/badge/协议-GPL--3.0--only-555555">
  </p>
</div>

**Zero Auto Tagger**（前身 AutoTagger，作者 Zero）是一款完全独立、本地运行的音乐元数据刮削与标签编辑工具。它可以自动匹配多个音乐数据源，批量补全歌名、歌手、专辑、年份、作词、作曲、流派等元数据，写入音频内嵌标签，内嵌或导出封面，下载并整理 LRC 歌词，还可以按规则批量重命名和整理歌曲文件。

> 支持 **Windows 10 / 11（x64）**，当前版本 **v1.7.0**。同时提供 **Windows 便携版** 与 **Windows 安装版**，并内置启动自动检查更新：优先访问 Gitee，失败时自动回退 GitHub；发现新版本时弹出提示并显示更新内容，点击“立即更新”后自动下载并安装。

## 下载

前往 Releases 页面下载最新版 **v1.7.0**：

- GitHub Releases：<https://github.com/doubao30/ZeroAutoTagger/releases>
- Gitee Releases：<https://gitee.com/zeroapp/ZeroAutoTagger/releases>

| 文件 | 说明 |
| --- | --- |
| `ZeroAutoTagger-v1.7.0-portable-win.exe` | **Windows 便携版**，单文件 exe，双击即用，无需安装。 |
| `ZeroAutoTagger-v1.7.0-setup-win.exe` | **Windows 安装版**，双击进入安装向导；默认创建桌面快捷方式和开始菜单快捷方式，支持从系统“应用和功能”卸载。 |
| `ZeroAutoTagger-v1.7.0-source.zip` | v1.7.0 对应源码包。 |
| `ZeroAutoTagger-v1.7.0-docs.docx` | v1.7.0 使用说明与交付文档。 |

历史版本 v1.3.1、v1.4.0、v1.5.0、v1.5.1、v1.6.0 的源码与 Release 资产在 GitHub 与 Gitee 两个平台同步保留。

### 安装版说明

- 默认安装到当前用户的 `%LOCALAPPDATA%\Programs\ZeroAutoTagger`，无需管理员权限。
- 默认勾选创建**桌面快捷方式**，并在开始菜单创建 **Zero Auto Tagger** 程序组（含主程序、使用说明、卸载入口）。
- 安装版会在程序目录生成 `unins000.exe`，自动更新时据此识别自身为安装版，下载 setup 安装包后静默覆盖安装并重启。

### 自动检查更新

便携版与安装版都会在每次启动时自动检查更新（也可在“帮助 → 检查更新”手动检查）：

1. 优先访问 **Gitee** 仓库 `zeroapp/ZeroAutoTagger` 的 Release；若 Gitee 无法访问或失败，自动回退到 **GitHub** 仓库 `doubao30/ZeroAutoTagger` 的 Release。
2. 比较版本号发现新版本后，在软件内弹窗提示，显示版本号与**完整更新内容（更新日志）**；不会在用户不知情时静默下载。
3. 用户点击“立即更新”后，自动下载与当前版本形态对应的安装包：便携版下载 `-portable-win.exe`，安装版下载 `-setup-win.exe`；点击“稍后提醒”可暂缓。
4. 下载完成后：便携版退出并自动替换自身 exe 后重启；安装版静默运行安装包覆盖安装并重启。

> Gitee 与 GitHub 两个更新源仓库地址均已内置，且 **Gitee 优先、GitHub 后备**；每次在 GitHub 或 Gitee 发布新版本时，Release 说明都会写明本次更新了什么内容。

## 软件截图

![Zero Auto Tagger 主界面](screenshots/01-main.png)

主界面：左边是封面、可编辑标签字段和歌词预览，右边是批量歌曲列表；顶部工具栏可完成改变工作目录、添加文件、全选、一键补全元数据、保存标签、写入封面、下载歌词、提取封面等操作。

![歌词下载与排版设置](screenshots/02-lyrics.png)

歌词设置：支持多歌词源匹配、时间轴与空白行清理、LRC 编码、双语排版预览等。

![封面选项](screenshots/03-cover.png)

封面与图片设置：封面搜索条件、内置图片压缩参数、艺术家连接符、ID3v2 / LRC 编码与歌词保存位置。

![重命名与整理设置](screenshots/04-organize.png)

重命名与整理：默认不整理歌曲文件，重命名格式默认是“歌曲名 - 歌手”；可选择按歌手或按专辑整理歌曲文件。

![性能与其他](screenshots/05-about.png)

性能与其他：超时时间、并发数量、界面语言，以及 Zero Auto Tagger v1.7.0、作者邮箱与“Gitee 优先、GitHub 回退”的自动更新说明。

## 主要功能

- **全自动匹配音乐数据源**：自动从多个平台搜索歌曲元数据，综合打分并按优先级补全。
- **全自动补全音乐标签**：歌名、歌手、专辑、专辑艺术家、年份、音轨号、碟号、流派、作曲、作词、版权、注释等字段一次补全；支持“只补空字段”。
- **批量写入音频标签**：支持 MP3、FLAC、M4A、OGG、OPUS、WAV、APE、WMA 等常见音频格式。
- **封面管理**：自动搜索、内嵌高清封面，也可单独保存到 `picture` 文件夹。
- **LRC 歌词管理**：自动匹配歌词源并另存为 `.lrc`，支持覆盖保存、时间轴清理、空白行清理、简繁转换和中英双语排版。
- **批量重命名与整理**：默认重命名格式为 `歌曲名 - 歌手`；可按歌手或按专辑整理歌曲文件，LRC 始终跟随歌曲原文件，封面 `picture` 文件夹与歌手/专辑文件夹并列。
- **本地运行**：所有音频处理都在本机完成，不需要上传音乐文件；软件不会收集你的音乐文件内容。
- **Zero 音乐图标**：保留经典音乐图标（蓝色圆角方块 + 白色音符 + 绿色对勾），底部加入“zero auto TAGGER”品牌小字，象征把每首歌的音乐信息核对完整。
- **双版本分发**：Windows 便携版（单文件即用）与 Windows 安装版（桌面快捷方式 + 开始菜单快捷方式）。
- **启动检查更新**：每次启动自动检查 Gitee（优先）与 GitHub，发现新版本弹窗显示更新内容，点击“立即更新”后自动下载并安装。

## 默认设置

- 写入音频标签：开启。
- 内嵌封面：开启。
- 默认将封面单独存文件夹：开启（文件夹名 `picture`，位于音乐根目录或歌曲目录）。
- 默认保存 LRC 歌词为另存文件：开启（默认保存在音乐根目录的 `lyrics` 文件夹）。
- 覆盖封面保存、覆盖歌词保存：开启。
- 歌曲文件整理：默认不整理；重命名默认开启，格式为“歌曲名 - 歌手”。
- 歌词下载四个来源全部开启；默认不翻译、不做简繁转换、以 UTF-8 保存。
- “一键补全”默认补全全部字段，不勾选“只补空字段”。

## 版本历史

- **v1.7.0**：软件图标改回经典音乐图标（蓝色圆角方块 + 白色音符 + 绿色对勾），底部加入“zero auto TAGGER”品牌小字；软件名称统一规范为 **Zero Auto Tagger**（技术名 `ZeroAutoTagger`）；启动检查更新改为先弹窗提示并展示更新日志，点击“立即更新”后才下载安装（Gitee 优先、GitHub 回退）；安装版与便携版均支持；GitHub 与 Gitee 同步发布全部新旧版本。
- **v1.6.0**：品牌整体升级为 **Zero Auto Tagger**（技术名/文件名/仓库名统一为 `ZeroAutoTagger`）；启用带 **Z** 元素的新图标与新版截图；新增 **Windows 安装版**（默认创建桌面与开始菜单快捷方式），与便携版并行发布；便携版与安装版均新增启动自动检查更新（Gitee 优先、GitHub 回退），发现新版本自动下载对应资产并安装重启；GitHub 与 Gitee 同步发布。
- **v1.5.1**：帮助菜单与关于页面联系方式更新为作者邮箱 **z18126222832@iCloud.com**，移除旧 QQ 联系方式；关于页面不再显示 macOS 支持信息；继续提供 Windows 10/11 x64 便携版。
- **v1.5.0**：改为只提供 Windows 10/11 x64 便携版，单文件 exe，双击即用；不再提供 Linux 版本。
- **v1.4.0**：增加作者联系方式；提供 Windows 便携版与源码编写版。
- **v1.3.1**：按用户指定的设置截图确定默认设置与“歌曲文件整理”规则（默认不整理；LRC 跟随歌曲文件；`picture` 与歌手/专辑文件夹并列；重命名默认“歌曲名 - 歌手”）。
- **v1.3.0**：重构设置界面与元数据刮削流程。

源码版本目录：

- [versions/v1.7.0](versions/v1.7.0)（当前最新）
- [versions/v1.6.0](versions/v1.6.0)
- [versions/v1.5.1](versions/v1.5.1)
- [versions/v1.5.0](versions/v1.5.0)
- [versions/v1.4.0](versions/v1.4.0)
- [versions/v1.3.1](versions/v1.3.1)

## 从源码运行

需要 Python 3.10 及以上版本（Windows）：

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r versions/v1.7.0/requirements.txt
python versions/v1.7.0/app.py
```

Windows 也可以直接双击 `versions/v1.7.0/运行源码版.bat`。

## 构建便携版与安装版

在 Windows 上执行（以 v1.7.0 目录为例）：

```powershell
cd versions\v1.7.0
pip install -r requirements.txt
python -m PyInstaller --clean --noconfirm ZeroAutoTagger.spec
```

构建产物为 `dist\ZeroAutoTagger.exe`，对应发布文件名为 `ZeroAutoTagger-v1.7.0-portable-win.exe`。

制作安装版需要安装 Inno Setup 6，并先准备文档：

```powershell
mkdir docs -Force
copy ..\..\docs\ZeroAutoTagger-使用说明与交付文档-v1.7.0.docx docs\ZeroAutoTagger-使用说明与交付文档.docx
iscc installer.iss
```

构建产物为 `dist\ZeroAutoTagger-v1.7.0-setup-win.exe`。

## 开源协议与第三方组件

本项目以 **GPL-3.0-only** 开源，完整条款见 [LICENSE](LICENSE)。

使用的第三方组件：PySide6（LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only）、mutagen（GPL-2.0-or-later）、zhconv（GPL-2.0-or-later）、Python（PSF-2.0）、PyInstaller（GPL-2.0-or-later，含 bootloader 例外）。详见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。

- 修改并分发本软件时，请遵守 GPL-3.0，公开修改后的完整源码。
- 本软件按“现状”提供，不附带任何明示或默示担保。

## 作者

- 作者：**Zero**
- 作者邮箱：**z18126222832@iCloud.com**
- 软件内“帮助”菜单点击“有问题？请发邮件”可一键复制作者邮箱并弹窗提示。
- 欢迎下载使用、通过邮箱反馈问题和提出改进建议。
