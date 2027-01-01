<div align="center">
  <img src="assets/ZeroAutoTagger_512.png" width="132" alt="Zero Auto Tagger 音乐图标（带 zero auto TAGGER 小字）">
  <h1>Zero Auto Tagger 音乐元数据工坊</h1>
  <p><strong>Zero · 全自动音乐元数据刮削与标签编辑工具</strong></p>
  <p>
    <img alt="平台" src="https://img.shields.io/badge/平台-Windows%2010%2F11%20x64%20%7C%20Android-2f6f9f">
    <img alt="版本" src="https://img.shields.io/badge/版本-v1.9.1-1f7a3b">
    <img alt="协议" src="https://img.shields.io/badge/协议-GPL--3.0--only-555555">
  </p>
</div>

**Zero Auto Tagger**（前身 AutoTagger，作者 Zero）是一款完全独立、本地运行的音乐元数据刮削与标签编辑工具。它可以自动匹配多个音乐数据源，批量补全歌名、歌手、专辑、年份、作词、作曲、流派等元数据，写入音频内嵌标签，内嵌或导出封面，下载并整理 LRC 歌词，还可以按规则批量重命名和整理歌曲文件。

> 支持 **Windows 10 / 11（x64）** 与 **Android 手机（arm64-v8a，Android 9.0 及以上）**，当前版本 **v1.9.1**。Windows 提供便携版与安装版，Android 提供 APK 运行版；手机端完整保留全部功能，并同时适配横屏与竖屏。

## 下载

前往 Releases 页面下载最新版 **v1.9.1**（优先 Gitee，GitHub 同步发布）：

- Gitee Releases：<https://gitee.com/zeroapp/ZeroAutoTagger/releases>
- GitHub Releases：<https://github.com/doubao30/ZeroAutoTagger/releases>

| 文件 | 说明 |
| --- | --- |
| `ZeroAutoTagger-v1.9.1-portable-win.exe` | **Windows 便携版**，单文件 exe，双击即用，无需安装；支持启动检查更新，新版本下载到当前软件所在文件夹。 |
| `ZeroAutoTagger-v1.9.1-setup-win.exe` | **Windows 安装版**，双击进入安装向导；默认创建桌面快捷方式和开始菜单快捷方式，支持从系统“应用和功能”卸载。 |
| `ZeroAutoTagger-v1.9.1-android.apk` | **Android 手机版（运行版）**，支持横屏与竖屏，完整保留全部功能。 |
| `ZeroAutoTagger-v1.9.1-source.zip` | v1.9.1 对应源码包。 |

历史版本 v1.3.1、v1.4.0、v1.5.0、v1.5.1、v1.6.0、v1.7.0、v1.8.0 的源码与 Release 资产在 GitHub 与 Gitee 两个平台同步保留。

### Windows 安装版说明

- 默认安装到当前用户的 `%LOCALAPPDATA%\Programs\ZeroAutoTagger`，无需管理员权限。
- 默认勾选创建**桌面快捷方式**，并在开始菜单创建 **Zero Auto Tagger** 程序组（含主程序、卸载入口）。
- 安装版会在程序目录生成 `unins000.exe`，自动更新时据此识别自身为安装版，下载 setup 安装包后静默覆盖安装并重启。

### Android 手机版说明

- 安装包适用于 Android 9.0 及以上、arm64-v8a 设备；首次安装需允许“安装未知来源应用”。
- **竖屏**：顶部为标题栏与快捷动作，中间为内容区，底部导航切换「歌曲列表 / 歌曲信息 / 处理日志」；点「全部功能」可打开完整功能面板。
- **横屏**：自动切换为左侧歌曲信息 + 右侧歌曲列表双栏布局，两边可同时查看操作。
- **屏幕适配**：列表、歌曲详情、处理日志、全部功能面板、触控文件浏览器、更新提示与设置页均按手机屏幕宽度自适应；设置页窄屏自动换行。
- **动画**：页面切换与弹层使用淡入动画，快捷动作与列表支持触控滑动。
- **存储权限**：Android 13 及以上首次使用请按软件内提示在系统设置中授予“音乐和音频”或“所有文件访问权限”，以便读取并写入音乐文件标签；目录和文件选择使用软件内置的触控文件浏览器。
- **更新检查**：Android 版启动时自动检查更新（Gitee 优先、GitHub 后备），发现新版本会显示版本号与更新内容，点击「前往下载」打开发布页获取最新 APK。

### 自动检查更新（Windows）

便携版与安装版都会在每次启动时自动检查更新（也可在“帮助 → 检查更新”手动检查）：

1. 优先访问 **Gitee** 仓库 `zeroapp/ZeroAutoTagger` 的 Release；若 Gitee 无法访问或失败，自动回退到 **GitHub** 仓库 `doubao30/ZeroAutoTagger` 的 Release。
2. 比较版本号发现新版本后，在软件内弹窗提示，显示新版本号与**完整更新内容（更新日志）**，询问是否更新；不会在用户不知情时静默下载。
3. 点击「立即更新」后自动下载对应的更新文件，Gitee 失败自动回退 GitHub：
   - **便携版**：自动下载便携版到**当前软件所在文件夹**（便携版放在桌面就下载到桌面，放在下载文件夹就下载到下载文件夹），文件名格式为 `ZeroAutoTagger-v版本号.exe`，例如 `ZeroAutoTagger-v1.9.1.exe`；原软件不覆盖，下载完成后可立即运行新版本。
   - **安装版**：自动下载 `-setup-win.exe`，静默覆盖安装并重启。
4. 点击「稍后提醒」可暂缓本次更新。

## 软件截图

### Windows 桌面版

![Zero Auto Tagger 主界面](screenshots/01-main.png)

主界面：左边是封面、可编辑标签字段和歌词预览，右边是批量歌曲列表；顶部工具栏可完成改变工作目录、添加文件、全选、一键补全元数据、保存标签、写入封面、下载歌词、提取封面等操作。

![歌词下载与排版设置](screenshots/02-lyrics.png)

歌词设置：支持多歌词源匹配、时间轴与空白行清理、歌词排版格式与歌词文件格式（LRC / LRC + TXT / 仅 TXT）、双语排版预览；歌词直接保存在歌曲所在文件夹。

![封面选项](screenshots/03-cover.png)

封面与图片设置：封面搜索条件、内置图片压缩参数、艺术家连接符、ID3v2 / LRC 编码与封面另存位置（`picture` 文件夹）。

![重命名与整理设置](screenshots/04-organize.png)

重命名与整理：默认不整理歌曲文件，重命名格式默认是“歌曲名 - 歌手”；可选择按歌手或按专辑整理歌曲文件。

![性能与其他](screenshots/05-about.png)

性能与其他：超时时间、并发数量、界面语言，以及 Zero Auto Tagger、作者邮箱与“Gitee 优先、GitHub 回退”的自动更新说明。

### Android 手机版

![Android 竖屏歌曲列表](screenshots/android-01-portrait-list.png)

Android 竖屏：顶部快捷动作胶囊 + 歌曲列表 + 底部导航，触控按钮适配手指点击。

![Android 竖屏歌曲信息](screenshots/android-02-portrait-detail.png)

Android 竖屏歌曲信息：封面、标签字段、歌词预览。

![Android 横屏双栏](screenshots/android-03-landscape-main.png)

Android 横屏：左侧歌曲信息 + 右侧歌曲列表双栏布局。

![Android 全部功能](screenshots/android-04-more.png)

Android「全部功能」面板：按分类集中展示全部桌面功能，可在手机上执行完整流程。

![Android 设置页](screenshots/android-05-settings.png)

Android 设置页：顶部横向分页标签，窄屏选项自动换行。

## 主要功能

- **全自动匹配音乐数据源**：自动从多个平台搜索歌曲元数据，综合打分并按优先级补全。
- **全自动补全音乐标签**：歌名、歌手、专辑、专辑艺术家、年份、音轨号、碟号、流派、作曲、作词、版权、注释等字段一次补全；支持“只补空字段”。
- **批量写入音频标签**：支持 MP3、FLAC、M4A、OGG、OPUS、WAV、APE、WMA 等常见音频格式。
- **封面管理**：自动搜索并把高清封面内嵌到音频标签；勾选“另存封面到文件夹”后，还会在歌曲所在文件夹（歌曲在桌面就保存到桌面）新建 `picture` 文件夹保存同名封面；不勾选时只内嵌封面，不新建文件夹。
- **LRC 歌词管理**：自动匹配歌词源并把歌词直接保存在歌曲所在文件夹，与歌曲同名，不再另建歌词文件夹；支持覆盖保存、时间轴清理、空白行清理、中英双语排版，并可选歌词文件格式（LRC / LRC + 纯文本 TXT / 仅 TXT）。
- **批量重命名与整理**：默认重命名格式为 `歌曲名 - 歌手`；可按歌手或按专辑整理歌曲文件，LRC 始终跟随歌曲原文件，封面 `picture` 文件夹与歌手/专辑文件夹并列。
- **本地运行**：所有音频处理都在本机完成，不需要上传音乐文件；软件不会收集你的音乐文件内容。
- **Zero 音乐图标**：保留经典音乐图标（蓝色圆角方块 + 白色音符 + 绿色对勾），底部加入“zero auto TAGGER”品牌小字，象征把每首歌的音乐信息核对完整。
- **三端分发**：Windows 便携版（单文件即用）、Windows 安装版（桌面快捷方式 + 开始菜单快捷方式）与 Android APK 运行版（横竖屏适配）。
- **启动检查更新**：每次启动自动检查 Gitee（优先）与 GitHub，发现新版本弹窗显示版本号与更新内容；便携版更新文件保留在当前软件所在文件夹。

## 默认设置

- 写入音频标签：开启。
- 内嵌封面：开启。
- 另存封面到文件夹：开启（在歌曲所在文件夹新建 `picture` 文件夹保存同名封面；歌曲在桌面就保存到桌面；不勾选时只内嵌到音频标签，不新建文件夹）。
- 覆盖封面保存、覆盖歌词保存：开启。
- 歌词保存位置：始终直接保存在歌曲所在文件夹，与歌曲同名，不另建歌词文件夹；旧版 `lyrics` 文件夹中的歌词会在处理时自动跟随歌曲移动。
- 歌词文件格式：默认 `LRC 歌词（.lrc）`，也可选 `LRC + 纯文本（.lrc + .txt）` 或 `仅纯文本（.txt）`。
- 歌曲文件整理：默认不整理；重命名默认开启，格式为“歌曲名 - 歌手”。
- 歌词下载四个来源全部开启；默认不翻译、不做简繁转换、以 UTF-8 保存。
- “一键补全”默认补全全部字段，不勾选“只补空字段”。

## 版本历史

- **v1.9.1**：修复自动更新后启动报错（Failed to load Python DLL … python312.dll）：更新启动脚本与“立即运行新版本”会清除 PyInstaller 旧临时目录环境变量并强制新进程重置环境；安装版改用目录版（onedir）打包，确保从 v1.8.0 / v1.9.0 自动更新后可直接正常启动；下载更新时新增 Content-Length 完整性校验与 PE 文件头校验。功能与设置保持不变，版本号递增至 v1.9.1。
- **v1.9.0**：整理封面与歌词的设置逻辑：移除“封面选项”里错放的“歌词 LRC 保存”区，在“封面选项”新增“封面另存 → 另存封面到文件夹”（默认开启，勾选时内嵌封面并在歌曲所在文件夹的 `picture` 文件夹另存，不勾选时只内嵌）；“一键补全”移除“默认将封面单独存文件夹”“默认保存 LRC 歌词为另存文件”，新增同步的“另存封面到文件夹”开关；歌词下载不再另建歌词文件夹，LRC 直接保存在歌曲所在文件夹并与歌曲同名；歌词下载新增“歌词文件格式”（LRC / LRC + TXT / 仅 TXT）。功能保持不变，版本号递增至 v1.9.0。
- **v1.8.0**：新增 **Android APK 运行版**，完整保留全部功能，适配手机横屏 / 竖屏并加入页面淡入动画与触控布局；版本号递增至 v1.8.0；Windows 便携版更新机制改进：启动弹出更新提示，显示版本号与更新内容，点击更新后自动下载便携版到当前软件所在文件夹，命名为 `ZeroAutoTagger-v版本号.exe`，原软件不覆盖；安装版更新保持静默覆盖安装；GitHub 与 Gitee 同步发布，优先 Gitee。
- **v1.7.0**：软件图标改回经典音乐图标（蓝色圆角方块 + 白色音符 + 绿色对勾），底部加入“zero auto TAGGER”品牌小字；软件名称统一规范为 **Zero Auto Tagger**；启动检查更新改为先弹窗提示并展示更新日志，点击“立即更新”后才下载安装（Gitee 优先、GitHub 回退）；安装版与便携版均支持。
- **v1.6.0**：品牌整体升级为 **Zero Auto Tagger**；新增 Windows 安装版，与便携版并行发布；新增启动自动检查更新。
- **v1.5.1**：帮助菜单与关于页面联系方式更新为作者邮箱 **z18126222832@iCloud.com**。
- **v1.5.0**：改为只提供 Windows 10/11 x64 便携版，单文件 exe，双击即用。
- **v1.4.0**：增加作者联系方式；提供 Windows 便携版与源码编写版。
- **v1.3.1**：确定默认设置与“歌曲文件整理”规则。
- **v1.3.0**：重构设置界面与元数据刮削流程。

源码版本目录：

- [versions/v1.9.1](versions/v1.9.1)（当前最新）
- [versions/v1.8.0](versions/v1.8.0)
- [versions/v1.7.0](versions/v1.7.0)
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
pip install -r versions/v1.9.1/requirements.txt
python versions/v1.9.1/app.py
```

Windows 也可以直接双击 `versions/v1.9.1/运行源码版.bat`。

## 构建便携版与安装版（Windows）

在 Windows 上执行（以 v1.9.1 目录为例）：

```powershell
cd versions\v1.9.1
pip install -r requirements.txt
python -m PyInstaller --clean --noconfirm ZeroAutoTagger.spec
```

构建产物为 `dist\ZeroAutoTagger.exe`，对应发布文件名为 `ZeroAutoTagger-v1.9.1-portable-win.exe`。

安装版使用目录版（onedir）打包，需要再执行：

```powershell
python -m PyInstaller --clean --noconfirm ZeroAutoTagger-onedir.spec
```

构建产物为 `dist\ZeroAutoTagger\ZeroAutoTagger.exe` 及 `_internal` 目录，然后制作安装版（需要安装 Inno Setup 6）：

```powershell
iscc installer.iss
```

构建产物为 `dist\ZeroAutoTagger-v1.9.1-setup-win.exe`。

## 构建 Android APK

Android 版基于 PySide6 for Android（python-for-android / buildozer）构建：

- 入口文件为 `app.py`（构建时复制为 `main.py`），手机端界面位于 `autotagger/mobile_ui.py`，自动根据 `platform_utils.is_android()` / 屏幕宽高选择触控布局。
- `buildozer.spec` 需声明 `orientation = all`、`android.manifest.orientation = fullSensor`、`android.archs = arm64-v8a`、`requirements = python3,shiboken6,PySide6,mutagen,zhconv` 以及网络与音频存储权限。
- 正式 APK 使用 PySide6 Android 官方工具打包，文件名为 `ZeroAutoTagger-v1.9.1-android.apk`。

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
