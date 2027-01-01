# -*- coding: utf-8 -*-
"""界面语言：简体中文 / 繁體中文 / English（英文缺失词条回退中文）。"""
from __future__ import annotations

from .textutil import to_traditional

_LANG = "zh_CN"

EN_MAP = {
    # 窗口 / 菜单
    "Zero Auto Tagger · 音乐元数据工坊": "Zero Auto Tagger · Music Metadata Studio",
    "文件(&F)": "File(&F)", "编辑(&E)": "Edit(&E)", "视图(&V)": "View(&V)",
    "工具(&T)": "Tools(&T)", "语言(&L)": "Language(&L)", "帮助(&H)": "Help(&H)",
    "批量(&B)": "Batch(&B)", "标签源(&S)": "Sources(&S)",
    "添加文件...": "Add Files...", "添加目录...": "Add Folder...",
    "添加文件夹...": "Add Folder...", "改变工作目录": "Change Work Folder",
    "管理目录...": "Manage Folders...", "刷新": "Refresh",
    "重新扫描当前工作目录": "Rescan Work Folders", "退出": "Exit",
    "全选": "Select All", "取消选定": "Deselect All", "保存标签": "Save Tags",
    "清除标签": "Clear Tags", "撤销": "Undo", "移除所选": "Remove Selected",
    "清空列表": "Clear List", "设置...": "Settings...", "选项...": "Options...",
    "显示日志": "Show Log", "重置列表列宽": "Reset Column Widths",
    "使用说明": "Help Guide", "检查更新": "Check for Updates", "关于": "About",
    "发现新版本": "New Version Available", "更新内容：": "What's New:",
    "立即更新": "Update Now", "稍后提醒": "Remind Me Later",
    "点击“立即更新”后将自动下载对应版本（便携版或安装版），下载完成后自动安装并重启软件。": "Click “Update Now” to download the right build (portable or installer) and install it automatically after download.",
    "有问题？请发邮件": "Questions? Email the Author",
    "复制作者邮箱：": "Copy author email: ",
    "联系作者": "Contact the Author", "作者邮箱：": "Author email: ",
    "有问题或建议？欢迎发邮件联系：": "Questions or suggestions? Email the author:",
    "邮箱地址已复制到剪贴板。": "The email address has been copied to the clipboard.",
    "简体中文": "简体中文", "繁體中文": "繁體中文", "English": "English",
    "一键刮削全部": "Scrape All Metadata", "停止": "Stop",
    "批量编辑标签": "Batch Edit Tags", "编辑标签": "Edit Tags",
    "管理标签源...": "Manage Sources...",
    # 工具栏
    "管理目录": "Manage Folders", "添加目录": "Add Folder", "添加文件": "Add Files",
    "写入封面": "Write Cover", "下载歌词": "Download Lyrics",
    "组合标签": "Batch Tag Editor", "一键补全元数据": "Auto-Fill All Metadata",
    "提取封面": "Extract Cover",
    "改变工作目录：把当前音乐文件夹切换为选中的目录": "Change the active music folder",
    "管理工作目录：添加、移除工作目录": "Manage music work folders",
    "添加目录：把音乐文件夹加入工作目录并扫描": "Add a music folder to work folders",
    "添加文件：只把音频文件加入列表": "Add individual audio files",
    "保存标签：把当前修改写入选中歌曲": "Save tag edits to selected files",
    "清除标签：清空选中歌曲的标签字段（再点保存标签写入）": "Clear tag fields of selected files (then Save Tags)",
    "撤销上一步修改": "Undo the last edit",
    "全选所有歌曲": "Select all tracks",
    "取消选定所有歌曲": "Clear selection",
    "刷新：重新读取当前目录和文件标签": "Refresh folders and tags",
    "写入封面：给选中歌曲补全并写入封面": "Fetch and write covers for selected tracks",
    "下载歌词：为选中歌曲另存同名 .lrc": "Download/export same-name .lrc for selected tracks",
    "组合标签：批量修改专辑、年份、音轨、碟号、流派等": "Batch edit album, year, track, disc, genre and more",
    "一键补全元数据：为全部歌曲刮削标签、封面和歌词": "Auto-fill metadata, covers and lyrics for all tracks",
    "提取封面：在 picture 文件夹保存同名封面": "Extract cover to picture/<song name>",
    # 表格 / 状态
    "文件名": "File Name", "目录": "Folder", "格式": "Format", "时长": "Length",
    "状态": "Status", "标题": "Title", "艺术家": "Artist", "专辑": "Album",
    "专辑艺术家": "Album Artist", "年份": "Year", "音轨号": "Track", "碟号": "Disc",
    "风格": "Genre", "作曲": "Composer", "作词": "Lyricist", "版权": "Copyright",
    "注释": "Comment", "歌词": "Lyrics", "封面": "Cover", "就绪": "Ready",
    "待处理": "Pending", "等待": "Waiting", "处理中…": "Processing…",
    "完成": "Done", "部分完成": "Partial", "未匹配": "Unmatched", "失败": "Failed",
    "已停止": "Stopped", "请选择歌曲": "Select a track", "无封面": "No cover",
    "来源：—": "Source: —", "歌词：—": "Lyrics: —",
    # 左侧字段 / 详情
    "工作目录": "Work Folders", "来源": "Source",
    # 设置导航
    "设置": "Settings", "标签源": "Tag Sources", "歌词下载": "Lyrics Download",
    "封面选项": "Cover Options", "一键补全": "Auto-Fill", "重命名与整理": "Rename & Organize",
    "性能与其他": "Performance & Advanced", "恢复默认": "Restore Defaults",
    "取消": "Cancel", "保存设置": "Save Settings",
    # 标签源页
    "统一数据源": "Unified Source", "按优先级多源互补（推荐）": "Multi-source by priority (recommended)",
    "启用": "Enabled", "数据源": "Source", "可提供的字段": "Available fields",
    "全选": "Select All", "取消选择": "Clear Selection", "上移": "Move Up", "下移": "Move Down",
    # 歌词页
    "启用歌词下载": "Enable lyrics download",
    "覆盖已存在的 .lrc": "Overwrite existing .lrc",
    "同时导出纯文本 .txt": "Also export plain .txt",
    "格式化时间轴（三位毫秒转两位毫秒）": "Normalize timestamps (3-digit ms to 2-digit ms)",
    "删除时间": "Remove timestamps", "删除空白文字的行": "Remove blank lines",
    "删除头部标签": "Remove header tags",
    "歌词格式": "Lyrics format", "歌词排版格式": "Lyrics layout",
    "歌词文件格式": "Lyrics file format",
    "LRC 歌词（.lrc，默认）": "LRC lyrics (.lrc, default)",
    "LRC 歌词 + 纯文本（.lrc + .txt）": "LRC lyrics + plain text (.lrc + .txt)",
    "仅纯文本歌词（.txt）": "Plain-text lyrics only (.txt)",
    "歌词后接翻译词（单行兼容，默认）": "Original followed by translation (single line, default)",
    "第一行歌词，第二行翻译词": "Original on line 1, translation on line 2",
    "上面翻译词，下面原词": "Translation on top, original below",
    "仅原版歌词（不合并译文）": "Original lyrics only",
    "LRC 内容预览": "LRC preview", "显示效果": "Display preview",
    # 封面选项
    "搜索条件": "Search criteria", "标题或文件名（必选）": "Title or file name (required)",
    "文件名": "File name", "艺术家": "Artist", "专辑": "Album",
    "内置图片设置": "Built-in image settings",
    "大小限制": "Size limit", "分辨率": "Resolution", "格式限制": "Format",
    "自动": "Auto", "固定 JPG": "Force JPG",
    "艺术家连接符": "Artist separator", "斜杠 /": "Slash /", "顿号 、": "Ideographic comma 、",
    "分号 ;": "Semicolon ;", "ID3v2 编码": "ID3v2 encoding",
    "LRC 文件编码": "LRC file encoding", "保存目录": "Save folder",
    "与歌曲目录相同": "Same as song folder", "自定义目录": "Custom folder",
    "文件名格式": "File name format", "与歌曲文件名相同": "Same as song file name",
    "艺术家 - 标题": "Artist - Title", "标题 - 艺术家": "Title - Artist",
    "保存文件标签的同时保存歌词 LRC 文件": "Save LRC file together with tags",
    "封面另存": "Save cover separately",
    "另存封面到文件夹": "Save cover to separate folder",
    # 一键补全
    "写入音频标签（元数据）": "Write audio tags (metadata)",
    "内嵌封面到音频": "Embed cover into audio",
    "写入音频标签": "Write audio tags",
    "内嵌封面": "Embed cover",
    "默认将封面单独存文件夹": "Save cover to separate folder by default",
    "默认保存 LRC 歌词为另存文件": "Save LRC lyrics as separate file by default",
    "覆盖封面保存": "Overwrite saved cover",
    "覆盖歌词保存": "Overwrite saved lyrics",
    "默认创建文件夹单独保存": "Create separate folder by default",
    "覆盖 picture 文件夹中的同名封面": "Overwrite same-name cover in picture folder",
    "只补空字段（已有非空标签不覆盖）": "Fill missing fields only",
    # 重命名与整理
    "识别成功后自动重命名音频文件": "Rename audio files after a successful match",
    "文件重命名格式": "File rename format",
    "歌手 - 歌曲名": "Artist - Song Title", "歌曲名 - 歌手": "Song Title - Artist",
    "仅歌曲名": "Song Title only", "音轨号 - 歌曲名 - 歌手": "Track - Title - Artist",
    "年份 - 专辑 - 歌曲名": "Year - Album - Title", "自定义模板": "Custom template",
    "整理歌曲文件": "Organize song files",
    "不整理（歌曲留在原文件夹）": "Do not organize (keep in original folder)",
    "整理歌词": "Organize lyrics", "不整理": "Do not organize",
    "按歌手分文件夹": "By artist folder", "按专辑分文件夹": "By album folder",
    # 性能
    "每个平台的超时时间：": "Timeout per source:", "同时处理的文件数：": "Parallel files:",
    "界面语言": "Interface language",
    # 主窗口菜单 / 工具栏 / 面板补充
    "文件": "File", "编辑": "Edit", "视图": "View", "工具": "Tools",
    "语言": "Language", "帮助": "Help", "批量": "Batch", "来源": "Source",
    "选项 / 设置...": "Options / Settings...",
    "组合标签编辑": "Batch Tag Editor",
    "标签源设置...": "Source Settings...",
    "从列表移除": "Remove from List",
    "显示 / 隐藏标签面板": "Show / Hide Tag Panel",
    "显示处理日志": "Show Processing Log",
    "关于 Zero Auto Tagger": "About Zero Auto Tagger",
    "完整流程处理选中歌曲": "Process Selected Tracks (Full)",
    "处理日志": "Processing Log",
    "大小": "Size",
    "歌曲信息": "Track Info", "未选中": "No selection",
    "选中歌曲后显示 LRC 歌词预览": "Select a track to preview its LRC lyrics",
    "无歌词文件": "No lyric file",
    "封面无法预览": "Cover preview unavailable",
    "就绪：请点击“改变工作目录”或“添加目录”加载音乐": "Ready: click Change Work Folder or Add Folder to load music",
}


def set_language(lang: str) -> None:
    global _LANG
    _LANG = lang if lang in ("zh_CN", "zh_TW", "en_US") else "zh_CN"


def get_language() -> str:
    return _LANG


def L(text: str) -> str:
    """把界面中文转换成当前语言。"""
    if not text:
        return text
    if _LANG == "zh_TW":
        return to_traditional(text)
    if _LANG == "en_US":
        return EN_MAP.get(text, text)
    return text


def option_label(raw: str) -> str:
    """下拉框已经按当前语言传入的选项文本无需再翻；此函数为兼容入口。"""
    return raw