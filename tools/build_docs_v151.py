# -*- coding: utf-8 -*-
import os
from pathlib import Path
from docx import Document
from docx.shared import Pt, Cm, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

REPO = Path(__file__).resolve().parents[1]
OUT = os.path.join(str(REPO), "docs", "使用说明与交付文档-v1.5.1.docx")
VERSION = "1.5.1"
EMAIL = "z18126222832@iCloud.com"
BLUE = RGBColor(0x2F, 0x6F, 0x9F)
DARK = RGBColor(0x1F, 0x2D, 0x3D)
GREY = RGBColor(0x59, 0x63, 0x6E)
GREEN = RGBColor(0x1F, 0x7A, 0x3B)

doc = Document()
sec = doc.sections[0]
sec.page_width = Cm(21.0)
sec.page_height = Cm(29.7)
sec.top_margin = Cm(2.0)
sec.bottom_margin = Cm(1.9)
sec.left_margin = Cm(2.1)
sec.right_margin = Cm(2.1)

# ---------- base styles ----------
def set_font(obj, name="微软雅黑", size=10.5, bold=None, color=None):
    f = obj.font
    f.name = name
    f.size = Pt(size)
    if bold is not None:
        f.bold = bold
    if color is not None:
        f.color.rgb = color
    rpr = obj._element.get_or_add_rPr() if hasattr(obj, "_element") else None
    if rpr is not None:
        rf = rpr.find(qn("w:rFonts"))
        if rf is None:
            rf = OxmlElement("w:rFonts"); rpr.append(rf)
        rf.set(qn("w:ascii"), name)
        rf.set(qn("w:hAnsi"), name)
        rf.set(qn("w:eastAsia"), name)

normal = doc.styles["Normal"]
normal.font.name = "微软雅黑"
normal.font.size = Pt(10.5)
normal.font.color.rgb = DARK
normal._element.rPr.rFonts.set(qn("w:eastAsia"), "微软雅黑")
normal.paragraph_format.line_spacing = 1.35
normal.paragraph_format.space_after = Pt(4)
normal.paragraph_format.space_before = Pt(0)

for sname, size in (("Heading 1", 15), ("Heading 2", 12.5), ("Heading 3", 11)):
    st = doc.styles[sname]
    st.font.name = "微软雅黑"
    st.font.size = Pt(size)
    st.font.bold = True
    st.font.color.rgb = BLUE
    st._element.rPr.rFonts.set(qn("w:eastAsia"), "微软雅黑")
    st.paragraph_format.space_before = Pt(12 if sname == "Heading 1" else 8)
    st.paragraph_format.space_after = Pt(4)

def shade(cell, hexcolor):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hexcolor)
    tcPr.append(shd)

def cell_margins(table, top=70, bottom=70, left=90, right=90):
    tblPr = table._tbl.tblPr
    mar = OxmlElement("w:tblCellMar")
    for k, v in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        e = OxmlElement(f"w:{k}"); e.set(qn("w:w"), str(v)); e.set(qn("w:type"), "dxa"); mar.append(e)
    tblPr.append(mar)

def set_repeat_header(row):
    trPr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:tblHeader"); el.set(qn("w:val"), "true"); trPr.append(el)

def set_cell(cell, text, bold=False, color=DARK, size=9.5, align=WD_ALIGN_PARAGRAPH.LEFT, fill=None):
    cell.text = ""
    p = cell.paragraphs[0]
    p.alignment = align
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.15
    r = p.add_run(str(text))
    set_font(r, "微软雅黑", size, bold, color)
    cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    if fill:
        shade(cell, fill)

def para(text="", bold=False, color=DARK, size=10.5, align=WD_ALIGN_PARAGRAPH.LEFT, before=0, after=4, indent=None):
    p = doc.add_paragraph()
    p.alignment = align
    p.paragraph_format.space_before = Pt(before)
    p.paragraph_format.space_after = Pt(after)
    if indent is not None:
        p.paragraph_format.first_line_indent = Cm(indent)
    r = p.add_run(text)
    set_font(r, "微软雅黑", size, bold, color)
    return p

def bullet(text, level=0):
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.left_indent = Cm(0.72 + 0.55 * level)
    p.paragraph_format.space_after = Pt(2)
    r = p.add_run(text)
    set_font(r, "微软雅黑", 10, False, DARK)
    return p

def numbered(text):
    p = doc.add_paragraph(style="List Number")
    p.paragraph_format.left_indent = Cm(0.72)
    p.paragraph_format.space_after = Pt(2)
    r = p.add_run(text)
    set_font(r, "微软雅黑", 10, False, DARK)
    return p

def h1(text):
    p = doc.add_heading(text, level=1)
    for r in p.runs: set_font(r, "微软雅黑", 15, True, BLUE)
    return p

def h2(text):
    p = doc.add_heading(text, level=2)
    for r in p.runs: set_font(r, "微软雅黑", 12.5, True, BLUE)
    return p

def table(headers, rows, widths=None, header_fill="2F6F9F", first_col_bold=False):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    cell_margins(t)
    hdr = t.rows[0]
    set_repeat_header(hdr)
    for i, h in enumerate(headers):
        set_cell(hdr.cells[i], h, bold=True, color=RGBColor(0xFF, 0xFF, 0xFF), size=9.5,
                 align=WD_ALIGN_PARAGRAPH.CENTER, fill=header_fill)
    for ri, row in enumerate(rows):
        cells = t.add_row().cells
        fill = "F3F8FC" if ri % 2 else None
        for ci, val in enumerate(row):
            set_cell(cells[ci], val, bold=(first_col_bold and ci == 0), size=9.3,
                     align=WD_ALIGN_PARAGRAPH.LEFT, fill=fill)
    if widths:
        for row in t.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Cm(w)
    doc.add_paragraph().paragraph_format.space_after = Pt(1)
    return t

def picture(filename, width_in=6.35):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(3)
    p.paragraph_format.space_after = Pt(2)
    p.add_run().add_picture(os.path.join(str(REPO), "screenshots", filename), width=Inches(width_in))

def caption(text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(8)
    r = p.add_run(text)
    set_font(r, "微软雅黑", 9, False, GREY)

def note(text, color="EEF5FB", border="2F6F9F"):
    t = doc.add_table(rows=1, cols=1)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell_margins(t, 110, 110, 150, 150)
    c = t.cell(0, 0)
    c.text = ""
    p = c.paragraphs[0]
    p.paragraph_format.space_after = Pt(0)
    r = p.add_run(text)
    set_font(r, "微软雅黑", 9.8, False, DARK)
    shade(c, "F2F8FD")
    tblPr = t._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single"); el.set(qn("w:sz"), "6"); el.set(qn("w:color"), "C9DFEF")
        borders.append(el)
    tblPr.append(borders)
    doc.add_paragraph().paragraph_format.space_after = Pt(1)

# ---------- header / footer ----------
header = sec.header
hp = header.paragraphs[0]
hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
hr = hp.add_run(f"AutoTagger 使用说明与交付文档 · v{VERSION}")
set_font(hr, "微软雅黑", 8.5, False, GREY)

footer = sec.footer
fp = footer.paragraphs[0]
fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = fp.add_run("第 ")
set_font(r, "微软雅黑", 8.5, False, GREY)
fld1 = OxmlElement("w:fldSimple"); fld1.set(qn("w:instr"), "PAGE")
fp._p.append(fld1)
r2 = fp.add_run(" 页 / 共 ")
set_font(r2, "微软雅黑", 8.5, False, GREY)
fld2 = OxmlElement("w:fldSimple"); fld2.set(qn("w:instr"), "NUMPAGES")
fp._p.append(fld2)
r3 = fp.add_run(" 页")
set_font(r3, "微软雅黑", 8.5, False, GREY)

# ---------- cover ----------
for _ in range(2):
    doc.add_paragraph()
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_after = Pt(6)
p.add_run().add_picture(os.path.join(str(REPO), "assets", "AutoTagger_512.png"), width=Inches(1.35))
para("AutoTagger · 音乐元数据工坊", bold=True, color=BLUE, size=25, align=WD_ALIGN_PARAGRAPH.CENTER, after=8)
para(f"使用说明与交付文档  ·  v{VERSION}", bold=True, color=DARK, size=15, align=WD_ALIGN_PARAGRAPH.CENTER, after=14)
para("Windows 10 / 11（x64）单文件便携版", color=GREY, size=11, align=WD_ALIGN_PARAGRAPH.CENTER, after=4)
para(f"作者邮箱：{EMAIL}", color=GREY, size=10.5, align=WD_ALIGN_PARAGRAPH.CENTER, after=22)
note("v1.5.1 更新要点：帮助菜单改为“有问题？请发邮件”，点击复制作者邮箱并弹窗提示；关于对话框与设置页“关于”只展示作者邮箱，移除旧 QQ 联系方式与 macOS 支持说明；继续仅提供 Windows 10/11 x64 便携版。")
doc.add_page_break()

# ---------- 1. 本次更新 ----------
h1("一、v1.5.1 更新说明")
para("本次在 v1.5.0 基础上更新联系方式与关于信息，保留全部默认设置、元数据补全、歌词下载、封面管理、重命名与整理规则，以及仅发布 Windows 便携版的分发方式。")
bullet("帮助菜单新增“有问题？请发邮件”，点击后自动复制作者邮箱 z18126222832@iCloud.com，并弹窗提示“邮箱地址已复制到剪贴板”。")
bullet("“关于 AutoTagger”对话框与设置页“关于”展示版本 v1.5.1、作者邮箱和 Windows 10/11（x64）单文件便携版支持说明，不再显示 macOS 支持信息。")
bullet("README、使用说明与交付文档、关于页截图同步移除旧 QQ 联系方式。")
bullet("版本号由 v1.5.0 递增为 v1.5.1；旧版本 v1.3.1、v1.4.0、v1.5.0 的 Release 与源码目录继续保留。")
note("帮助菜单路径：帮助 → 有问题？请发邮件。菜单项提示为“复制作者邮箱：z18126222832@iCloud.com”。")

# ---------- 2. 软件简介 ----------
h1("二、软件简介与主要功能")
para("AutoTagger 是一款完全独立、本地运行的音乐元数据刮削与标签编辑工具。软件根据音频已有标签与文件名线索，在多个音乐数据源中自动匹配歌曲信息，批量补全标签、封面与歌词，并按规则重命名和整理歌曲文件。")
table(["功能模块", "说明"], [
    ("全自动匹配与补全", "自动搜索歌名、歌手、专辑、专辑艺术家、年份、音轨号、碟号、流派、作词、作曲、版权、注释等字段并写入音频标签；支持“只补空字段”。"),
    ("支持格式", "MP3、FLAC、M4A、OGG、OPUS、WAV、APE、WMA、AIFF、DSF、WV 等常见音频格式。"),
    ("封面管理", "自动匹配并内嵌高清封面，也可单独保存到 picture 文件夹；支持“提取封面”。"),
    ("歌词管理", "多歌词源匹配，支持 LRC 另存、内嵌、时间轴与空行清理、简繁转换、中英双语排版。"),
    ("重命名与整理", "默认重命名格式为“歌曲名 - 歌手”；可选不整理、按歌手或按专辑整理歌曲文件，LRC 跟随歌曲原文件。"),
    ("本地运行", "所有音频处理均在本机完成，不上传音乐文件，不收集音乐文件内容。"),
], widths=[4.0, 12.6], first_col_bold=True)

# ---------- 3. 交付清单 ----------
h1("三、运行环境与交付清单")
para("支持系统：Windows 10 / 11（x64）。不提供 macOS、Linux 或安装版。Windows 便携版为单文件 exe，复制到任意文件夹后双击即可运行，无需安装；配置文件保存在 %APPDATA%\\AutoTagger\\config.json。")
table(["文件 / 路径", "说明"], [
    (f"AutoTagger-v{VERSION}-portable-win.exe", "Windows 10/11 x64 单文件便携版，双击即用。"),
    (f"AutoTagger-v{VERSION}-source.zip", "对应版本源码包：源码、资源图标、README、requirements.txt 与 Windows 打包配置。"),
    (f"AutoTagger-v{VERSION}-docs.docx", "本使用说明与交付文档。"),
    ("screenshots/01-main.png 等", "仓库内的软件截图，README 与发布说明同步引用。"),
    ("README.md", "仓库主页使用说明，含下载、功能、默认设置与版本记录。"),
], widths=[6.3, 10.3])
para("Releases 页面同时保留历史版本 v1.3.1、v1.4.0、v1.5.0 的便携版、源码压缩包与文档，便于按版本下载。", color=GREY, size=9.8)

# ---------- 4. 界面与截图 ----------
h1("四、界面展示")
h2("1. 主界面")
picture("01-main.png", 6.5)
caption("图 1  主界面：左侧封面、标签字段与歌词预览；右侧批量歌曲列表；顶部为常用工具栏。")
para("主界面支持拖拽导入、批量多选、字段批量修改、保存标签、撤销、写入封面、下载歌词和一键补全元数据。工具栏中的“提取封面”可把选中歌曲的封面保存到 picture 文件夹。")

h2("2. 关键设置页")
picture("02-lyrics.png", 6.1)
caption("图 2  歌词下载与排版设置：支持多歌词源、时间轴处理、LRC 编码与双语预览。")
picture("03-cover.png", 6.1)
caption("图 3  封面选项：搜索条件、图片压缩上限、编码与歌词保存设置。")
picture("04-organize.png", 6.1)
caption("图 4  重命名与整理：默认不整理歌曲文件；可切换按歌手或按专辑整理。")
picture("05-about.png", 6.1)
caption("图 5  性能与其他：超时时间、并发数量、界面语言，以及版本 v1.5.1 与作者邮箱。")

# ---------- 5. 使用流程 ----------
h1("五、使用流程")
h2("1. 导入音乐")
para("启动软件后会自动读取最近使用的工作目录并扫描音频；也可以点击“改变工作目录”“添加目录”或“添加文件”导入音乐。支持直接把文件或文件夹拖入窗口。")
h2("2. 单曲与多曲编辑")
para("在右侧列表选中一首或多首歌曲，左侧显示第一首的字段、封面与歌词。直接修改左侧字段会应用到全部选中歌曲，状态列显示“已修改”；点击“保存标签”写入文件，或点击“撤销”恢复。")
h2("3. 一键补全元数据")
para("不需要选中歌曲。点击工具栏“一键补全元数据”或菜单“批量 → 一键补全元数据”，程序在后台逐首执行：多源匹配元数据 → 补全作词/作曲 → 处理封面 → 抓取并排版歌词 → 写入标签与内嵌歌词 → 按设置重命名/整理歌曲 → 保存 LRC 与 picture 封面。状态栏显示进度与“停止”按钮。", indent=0.0)
h2("4. 单项操作")
table(["操作", "作用"], [
    ("写入封面", "仅匹配封面并内嵌；按设置决定是否写入 picture 文件夹。"),
    ("下载歌词", "仅下载歌词并另存 .lrc；不修改音频标签。"),
    ("组合标签编辑", "弹窗中只填需要修改的字段，留空保持原值；应用后保存标签写盘。"),
    ("提取封面", "优先读取歌曲内嵌封面；没有则在线匹配，保存到 picture 文件夹。"),
    ("保存标签", "写入字段与封面，并按设置重命名/整理歌曲、同步 LRC 与 picture。"),
], widths=[4.0, 12.6], first_col_bold=True)

# ---------- 6. 帮助菜单 ----------
h1("六、帮助菜单与联系方式")
para(f"“帮助”菜单包含三项：使用说明（F1）、有问题？请发邮件、关于 AutoTagger。点击“有问题？请发邮件”后，软件会把作者邮箱 {EMAIL} 复制到系统剪贴板，并弹窗提示“邮箱地址已复制到剪贴板”。")
para(f"“关于 AutoTagger”对话框与 设置 → 性能与其他 的“关于”区域显示：AutoTagger v{VERSION}、作者邮箱 {EMAIL}、原生 Qt（PySide6 / C++）界面说明，以及“支持 Windows 10 / 11（x64）· 单文件便携版”。")
table(["项目", "当前内容"], [
    ("菜单项", "有问题？请发邮件"),
    ("鼠标提示", f"复制作者邮箱：{EMAIL}"),
    ("点击行为", f"复制 {EMAIL} 到剪贴板，并弹窗提示“邮箱地址已复制到剪贴板。”"),
    ("关于对话框", f"显示版本 v{VERSION}、支持系统与作者邮箱；不再显示 QQ 联系方式与 macOS 支持信息。"),
    ("设置页“关于”", f"显示 v{VERSION}、作者邮箱与 Windows 10/11（x64）单文件便携版说明。"),
], widths=[4.0, 12.6], first_col_bold=True)

# ---------- 7. 默认设置与整理规则 ----------
h1("七、默认设置与歌曲文件整理规则")
table(["设置分组", "默认值"], [
    ("写入与封面", "写入音频标签：开；内嵌封面：开；默认将封面单独存文件夹：开（picture）；覆盖封面保存：开。"),
    ("歌词", "启用歌词下载：开；QQ音乐歌词 / 网易云歌词 / 酷狗歌词 / LRCLIB 全开；覆盖已存在 .lrc：开；同时导出 .txt：关；格式化时间轴：开；删除时间：开；删除空白行：开；删除头部标签：关；单行兼容排版。"),
    ("重命名与整理", "重命名默认开启，格式为“歌曲名 - 歌手”；歌曲文件整理默认不整理，可选按歌手或按专辑；LRC 始终跟随歌曲文件；picture 与歌手/专辑文件夹并列。"),
    ("一键补全", "写入音频标签、内嵌封面、封面单独存文件夹、LRC 另存、覆盖封面、覆盖歌词：默认开；只补空字段：默认关。"),
    ("性能与语言", "超时 12 秒；同时处理 6 个文件；界面语言简体中文（可选繁體中文 / English）。"),
], widths=[3.5, 13.1], first_col_bold=True)
para("歌曲文件整理示例：默认不整理时，歌曲留在原目录并按“歌曲名 - 歌手”重命名，LRC 位于音乐根目录/lyrics/，封面位于歌曲所在目录/picture/；选择按歌手或按专辑后，歌曲与同名 LRC 移入对应歌手/专辑文件夹，picture 文件夹仍位于音乐根目录，与歌手/专辑文件夹并列。")
note("提示：以上为默认值。你可以在 设置 中按需调整；修改后保存设置，主窗口菜单、工具栏与表头会随界面语言即时切换。")

# ---------- 8. 构建与源码运行 ----------
h1("八、源码运行与 Windows 便携版构建")
para("源码运行需要 Python 3.10 及以上（推荐 3.12）。在 Windows 上执行：")
for line in ["python -m venv .venv", ".venv\\Scripts\\activate", "pip install -r requirements.txt", "python app.py"]:
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(0.7)
    p.paragraph_format.space_after = Pt(1)
    r = p.add_run(line); set_font(r, "Consolas", 9.5, False, DARK)
para("Windows 也可以直接双击“运行源码版.bat”。构建单文件便携版：", before=4)
for line in ["pip install -r requirements.txt", "python -m PyInstaller --clean --noconfirm AutoTagger.spec"]:
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(0.7)
    p.paragraph_format.space_after = Pt(1)
    r = p.add_run(line); set_font(r, "Consolas", 9.5, False, DARK)
para(f"构建产物为 dist\\AutoTagger.exe，对应发布文件名为 AutoTagger-v{VERSION}-portable-win.exe。命令行模式示例：", before=4)
p = doc.add_paragraph()
p.paragraph_format.left_indent = Cm(0.7)
p.paragraph_format.space_after = Pt(6)
r = p.add_run(f'AutoTagger-v{VERSION}-portable-win.exe --cli --dir "D:\\Music" --dry-run')
set_font(r, "Consolas", 9.5, False, DARK)
para("技术栈：Python + PySide6（Qt 6 原生 C++ 界面库的官方绑定）+ mutagen。PyInstaller 负责 Windows 单文件便携版打包，图标使用 assets/AutoTagger.ico。")

# ---------- 9. 版本记录 ----------
h1("九、版本记录")
table(["版本", "说明"], [
    ("v1.5.1", f"联系方式更新为作者邮箱 {EMAIL}：帮助菜单改为“有问题？请发邮件”，点击复制邮箱并弹窗；关于对话框与设置页“关于”移除 QQ 与 macOS 文案；继续仅提供 Windows 10/11 x64 便携版。"),
    ("v1.5.0", "改为只发布 Windows 10/11 x64 单文件便携版，不再提供 Linux 版本。"),
    ("v1.4.0", "加入作者联系方式；提供 Windows 便携版与源码编写版。"),
    ("v1.3.1", "默认设置对齐截图；明确歌曲文件整理与 LRC、picture 路径规则；重命名默认“歌曲名 - 歌手”。"),
    ("v1.3.0", "重构设置界面、主窗口工作流与元数据补全流程。"),
], widths=[2.2, 14.4], first_col_bold=True)
para("历史版本目录与 Release 资产继续保留；最新版本为 v1.5.1。", color=GREY, size=9.8)

# ---------- 10. 联系 ----------
h1("十、联系与反馈")
para(f"作者邮箱：{EMAIL}")
para("软件内路径：帮助 → 有问题？请发邮件（点击即可复制邮箱并弹窗提示）。")
para("欢迎通过邮箱反馈使用问题、提交改进建议，或在 GitHub 仓库的 Releases 页面查看最新版本。")

for p in doc.paragraphs:
    if not p.text.strip() and len(p.runs) == 0:
        continue

doc.save(OUT)
print("saved", OUT)
