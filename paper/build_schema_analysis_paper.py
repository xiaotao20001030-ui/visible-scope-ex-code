"""Build a polished Chinese research-paper draft from frozen schema-analysis results."""

from pathlib import Path
import re
from textwrap import wrap

from PIL import Image, ImageDraw, ImageFont
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor


PACKAGE = Path(__file__).resolve().parents[1]
WORKSPACE = PACKAGE
SOURCE = PACKAGE / "experiments/01_BIRD_Core_Dose_GRAST"
OUT_DIR = PACKAGE / "paper/generated_base"
ASSET_DIR = OUT_DIR / "_assets"
OUTPUT = OUT_DIR / "小型Text_to_SQL模型Schema选择非对称错误成本分析_论文初稿_20261106.docx"

FONT_LATIN = "Arial"
# macOS exposes this TTC to LibreOffice under its actual family name rather
# than the Finder/Word alias "Hiragino Sans GB".  Using the real family name
# keeps Chinese glyphs visible in both Word and headless PDF rendering.
FONT_CJK = "Arial Unicode MS"
FONT_SERIF_CJK = "Arial Unicode MS"
NAVY = "17365D"
MID_BLUE = "3E6F93"
PALE_BLUE = "EAF2F8"
PALE_GRAY = "F5F6F7"
BORDER = "D9D9D9"
TEXT_GRAY = "4A4A4A"


def set_run_font(run, size=None, bold=None, color="000000", italic=None, serif=False):
    # The bundled LibreOffice renderer reliably exposes Hiragino Sans GB to all
    # script ranges. Using a Latin family for ascii/hAnsi can make it ignore the
    # eastAsia fallback and silently drop Chinese glyphs, so keep one family.
    font_name = FONT_CJK
    run.font.name = font_name
    rpr = run._element.get_or_add_rPr()
    rpr.rFonts.set(qn("w:ascii"), font_name)
    rpr.rFonts.set(qn("w:hAnsi"), font_name)
    rpr.rFonts.set(qn("w:eastAsia"), font_name)
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic
    run.font.color.rgb = RGBColor.from_string(color)


def add_internal_hyperlink(paragraph, text, anchor, size=10.0, bold=False, italic=False):
    """Add a Word-internal hyperlink that jumps to a named bookmark."""
    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("w:anchor"), anchor)
    hyperlink.set(qn("w:history"), "1")
    run = paragraph.add_run(text)
    set_run_font(run, size, bold=bold, italic=italic, color="0563C1", serif=True)
    run.font.underline = True
    hyperlink.append(run._r)
    paragraph._p.append(hyperlink)
    return hyperlink


def add_text_with_citation_links(paragraph, text, size=10.0, bold=False, italic=False, serif=True):
    """Write text while linking every numeric citation to its reference entry."""
    cursor = 0
    for match in re.finditer(r"\[(\d+)\]", text):
        if match.start() > cursor:
            run = paragraph.add_run(text[cursor : match.start()])
            set_run_font(run, size, bold=bold, italic=italic, serif=serif)
        add_internal_hyperlink(
            paragraph,
            match.group(0),
            f"ref_{match.group(1)}",
            size=size,
            bold=bold,
            italic=italic,
        )
        cursor = match.end()
    if cursor < len(text):
        run = paragraph.add_run(text[cursor:])
        set_run_font(run, size, bold=bold, italic=italic, serif=serif)


def remove_title_border(paragraph):
    ppr = paragraph._p.get_or_add_pPr()
    border = ppr.find(qn("w:pBdr"))
    if border is not None:
        ppr.remove(border)


def set_cell_margins(cell, top=85, start=95, bottom=85, end=95):
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in("w:tcMar")
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for key, value in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = tc_mar.find(qn(f"w:{key}"))
        if node is None:
            node = OxmlElement(f"w:{key}")
            tc_mar.append(node)
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")


def set_cell_shading(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:fill"), fill)


def set_cell_width(cell, width_inches):
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_w = tc_pr.find(qn("w:tcW"))
    if tc_w is None:
        tc_w = OxmlElement("w:tcW")
        tc_pr.append(tc_w)
    tc_w.set(qn("w:w"), str(int(width_inches * 1440)))
    tc_w.set(qn("w:type"), "dxa")


def set_table_borders(table, color=BORDER, size="5"):
    tbl_pr = table._tbl.tblPr
    borders = tbl_pr.find(qn("w:tblBorders"))
    if borders is None:
        borders = OxmlElement("w:tblBorders")
        tbl_pr.append(borders)
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        node = borders.find(qn(f"w:{edge}"))
        if node is None:
            node = OxmlElement(f"w:{edge}")
            borders.append(node)
        node.set(qn("w:val"), "single")
        node.set(qn("w:sz"), size)
        node.set(qn("w:color"), color)


def set_repeat_header(row):
    tr_pr = row._tr.get_or_add_trPr()
    node = OxmlElement("w:tblHeader")
    node.set(qn("w:val"), "true")
    tr_pr.append(node)


def prevent_row_split(row):
    tr_pr = row._tr.get_or_add_trPr()
    node = OxmlElement("w:cantSplit")
    tr_pr.append(node)


def add_page_number(paragraph):
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = paragraph.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_end)
    set_run_font(run, 8.5, color="666666")


def add_body(doc, text, indent=True, space_after=4.5, keep_next=False):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.06
    p.paragraph_format.space_after = Pt(min(space_after, 2.5))
    p.paragraph_format.keep_with_next = keep_next
    if indent:
        p.paragraph_format.first_line_indent = Inches(0.30)
    add_text_with_citation_links(p, text, size=10.0, serif=True)
    return p


def add_body_runs(doc, runs, indent=True, space_after=4.5):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.06
    p.paragraph_format.space_after = Pt(min(space_after, 2.5))
    if indent:
        p.paragraph_format.first_line_indent = Inches(0.30)
    for text, bold, italic in runs:
        add_text_with_citation_links(p, text, size=10.0, bold=bold, italic=italic, serif=True)
    return p


def add_heading(doc, text, level=1):
    p = doc.add_heading(text, level=level)
    p.paragraph_format.keep_with_next = True
    p.paragraph_format.space_before = Pt(8 if level == 1 else 5)
    p.paragraph_format.space_after = Pt(3)
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    size = 13 if level == 1 else 11.5
    for run in p.runs:
        set_run_font(run, size, bold=True)
    return p


def add_contribution(doc, number, title, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.left_indent = Inches(0.28)
    p.paragraph_format.first_line_indent = Inches(-0.28)
    p.paragraph_format.line_spacing = 1.05
    p.paragraph_format.space_after = Pt(2)
    r = p.add_run(f"{number}  {title}  ")
    set_run_font(r, 10.0, bold=True, serif=True)
    add_text_with_citation_links(p, text, size=10.0, serif=True)


def add_caption(doc, text, kind="table"):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    p.paragraph_format.space_before = Pt(3)
    p.paragraph_format.space_after = Pt(2)
    set_run_font(p.add_run(text), 9.0, bold=(kind == "table"), color="222222", serif=True)
    return p


def add_table(doc, caption, headers, rows, widths, numeric_cols=(), font_size=9.0):
    add_caption(doc, caption, "table")
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    set_table_borders(table)
    header = table.rows[0]
    set_repeat_header(header)
    prevent_row_split(header)
    for i, (cell, text) in enumerate(zip(header.cells, headers)):
        set_cell_width(cell, widths[i])
        set_cell_shading(cell, NAVY)
        set_cell_margins(cell, 65, 75, 65, 75)
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.05
        set_run_font(p.add_run(str(text)), font_size, bold=True, color="FFFFFF")
    for row_i, values in enumerate(rows):
        row = table.add_row()
        prevent_row_split(row)
        for col_i, (cell, value) in enumerate(zip(row.cells, values)):
            set_cell_width(cell, widths[col_i])
            if row_i % 2:
                set_cell_shading(cell, PALE_BLUE)
            set_cell_margins(cell, 55, 75, 55, 75)
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if col_i in numeric_cols else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.08
            set_run_font(p.add_run(str(value)), font_size, serif=True)

    # Rows remain indivisible and headers repeat, but the table may cross a page
    # boundary.  Conference manuscripts otherwise waste substantial space when
    # a medium-sized result table is forced wholesale onto the next page.
    after = doc.add_paragraph()
    after.paragraph_format.space_after = Pt(1)
    return table


def add_picture(doc, path, caption, width=6.85):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    p.paragraph_format.space_before = Pt(3)
    p.paragraph_format.space_after = Pt(1)
    shape = p.add_run().add_picture(str(path), width=Inches(width))
    shape._inline.docPr.set("descr", caption)
    shape._inline.docPr.set("title", caption)
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.space_after = Pt(3)
    set_run_font(cap.add_run(caption), 9.0, color="333333", serif=True)


def add_reference(doc, index, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.left_indent = Inches(0.28)
    p.paragraph_format.first_line_indent = Inches(-0.28)
    p.paragraph_format.line_spacing = 1.0
    p.paragraph_format.space_after = Pt(1)
    bookmark_id = str(10000 + index)
    bookmark_start = OxmlElement("w:bookmarkStart")
    bookmark_start.set(qn("w:id"), bookmark_id)
    bookmark_start.set(qn("w:name"), f"ref_{index}")
    p._p.append(bookmark_start)
    run = p.add_run(f"[{index}] {text}")
    set_run_font(run, 8.5, serif=True)
    bookmark_end = OxmlElement("w:bookmarkEnd")
    bookmark_end.set(qn("w:id"), bookmark_id)
    p._p.append(bookmark_end)


def add_page_break(doc):
    p = doc.add_paragraph()
    p.add_run().add_break(WD_BREAK.PAGE)


def rounded_box(draw, xy, fill, outline, text, font, text_fill="#000000", radius=24):
    draw.rounded_rectangle(xy, radius=radius, fill=fill, outline=outline, width=3)
    x1, y1, x2, y2 = xy
    bbox = draw.multiline_textbbox((0, 0), text, font=font, spacing=8, align="center")
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    draw.multiline_text(((x1 + x2 - tw) / 2, (y1 + y2 - th) / 2), text, font=font, fill=text_fill, spacing=8, align="center")


def arrow(draw, start, end, fill="#3E6F93", width=6):
    draw.line([start, end], fill=fill, width=width)
    x2, y2 = end
    x1, y1 = start
    dx, dy = x2 - x1, y2 - y1
    length = max((dx * dx + dy * dy) ** 0.5, 1)
    ux, uy = dx / length, dy / length
    px, py = -uy, ux
    base_x, base_y = x2 - ux * 22, y2 - uy * 22
    points = [(x2, y2), (base_x + px * 12, base_y + py * 12), (base_x - px * 12, base_y - py * 12)]
    draw.polygon(points, fill=fill)


def make_flow_figure(path):
    img = Image.new("RGB", (1800, 590), "white")
    draw = ImageDraw.Draw(img)
    font_path = "/System/Library/Fonts/Hiragino Sans GB.ttc"
    title_font = ImageFont.truetype(font_path, 38)
    box_font = ImageFont.truetype(font_path, 29)
    small_font = ImageFont.truetype(font_path, 25)
    draw.text((70, 35), "冻结协议下的配对干预与跨数据集验证", font=title_font, fill="#17365D")
    boxes = [
        ((60, 155, 320, 345), "数据与协议\nBIRD 1534\nSpider 1034"),
        ((390, 120, 690, 380), "Schema 干预\n列序打乱\n加入干扰列\n删除 Gold 列"),
        ((760, 155, 1040, 345), "本地生成模型\nQwen3 0.6B\nQwen2.5 Coder 1.5B"),
        ((1110, 155, 1370, 345), "执行评分\n统一 SQLite\nSpider 原版评测"),
        ((1440, 120, 1740, 380), "配对分析\n翻转与剂量曲线\nBootstrap 区间\n数据库成组稳健性"),
    ]
    for i, (xy, text) in enumerate(boxes):
        fill = "#EAF2F8" if i % 2 == 0 else "#F5F6F7"
        rounded_box(draw, xy, fill, "#3E6F93", text, box_font)
    for i in range(len(boxes) - 1):
        x1 = boxes[i][0][2]
        y1 = (boxes[i][0][1] + boxes[i][0][3]) / 2
        x2 = boxes[i + 1][0][0]
        y2 = (boxes[i + 1][0][1] + boxes[i + 1][0][3]) / 2
        arrow(draw, (x1 + 8, y1), (x2 - 8, y2))
    draw.text((395, 455), "真实排序验证  GRAST 不同 K 预算  A 集选 K  B 集报告", font=small_font, fill="#4A4A4A")
    draw.text((395, 510), "失败方法复盘  E3 v1 换列分析  只删不加剪枝", font=small_font, fill="#4A4A4A")
    img.save(path, quality=95)


def plot_panel(draw, box, title, x_values, series, y_min, y_max, y_ticks, x_labels, fonts):
    x1, y1, x2, y2 = box
    title_font, label_font, tick_font = fonts
    draw.text((x1, y1 - 52), title, font=title_font, fill="#17365D")
    left, top, right, bottom = x1 + 95, y1 + 10, x2 - 35, y2 - 75
    draw.line((left, top, left, bottom), fill="#333333", width=3)
    draw.line((left, bottom, right, bottom), fill="#333333", width=3)
    for tick in y_ticks:
        yy = bottom - (tick - y_min) / (y_max - y_min) * (bottom - top)
        draw.line((left, yy, right, yy), fill="#E3E6E8", width=2)
        text = f"{tick:g}"
        bbox = draw.textbbox((0, 0), text, font=tick_font)
        draw.text((left - 14 - (bbox[2] - bbox[0]), yy - 12), text, font=tick_font, fill="#333333")
    for i, label in enumerate(x_labels):
        xx = left + i * (right - left) / (len(x_labels) - 1)
        draw.line((xx, bottom, xx, bottom + 8), fill="#333333", width=2)
        bbox = draw.textbbox((0, 0), str(label), font=tick_font)
        draw.text((xx - (bbox[2] - bbox[0]) / 2, bottom + 14), str(label), font=tick_font, fill="#333333")
    for name, values, color in series:
        pts = []
        for i, val in enumerate(values):
            xx = left + i * (right - left) / (len(values) - 1)
            yy = bottom - (val - y_min) / (y_max - y_min) * (bottom - top)
            pts.append((xx, yy))
        draw.line(pts, fill=color, width=6)
        for xx, yy in pts:
            draw.ellipse((xx - 8, yy - 8, xx + 8, yy + 8), fill=color, outline="white", width=2)
    legend_x = left + 10
    legend_y = top + 12
    for name, _values, color in series:
        draw.line((legend_x, legend_y + 12, legend_x + 45, legend_y + 12), fill=color, width=6)
        draw.text((legend_x + 58, legend_y), name, font=label_font, fill="#333333")
        legend_y += 38


def make_k_figure(path):
    img = Image.new("RGB", (1800, 760), "white")
    draw = ImageDraw.Draw(img)
    font_path = "/System/Library/Fonts/Supplemental/Arial.ttf"
    bold_path = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
    fonts = (
        ImageFont.truetype(bold_path, 31),
        ImageFont.truetype(font_path, 23),
        ImageFont.truetype(font_path, 22),
    )
    ks = [8, 16, 24, 32, 48, 64]
    plot_panel(
        draw,
        (70, 100, 890, 700),
        "A split execution accuracy",
        ks,
        [
            ("Qwen3-0.6B", [12.65, 11.99, 12.39, 12.39, 11.86, 12.13], "#2C7FB8"),
            ("Qwen2.5-Coder-1.5B", [22.56, 23.73, 23.34, 22.43, 21.25, 22.29], "#F28E2B"),
        ],
        10,
        25,
        [10, 15, 20, 25],
        ks,
        fonts,
    )
    plot_panel(
        draw,
        (960, 100, 1730, 700),
        "Gold-column recall",
        ks,
        [("GRAST ranking", [72.10, 85.47, 90.93, 94.28, 97.87, 99.14], "#59A14F")],
        65,
        100,
        [65, 75, 85, 95, 100],
        ks,
        fonts,
    )
    label_font = ImageFont.truetype(font_path, 24)
    draw.text((785, 720), "Top-K columns", font=label_font, fill="#333333")
    img.save(path, quality=95)


def make_flip_figure(path):
    img = Image.new("RGB", (1700, 650), "white")
    draw = ImageDraw.Draw(img)
    font_path = "/System/Library/Fonts/Hiragino Sans GB.ttc"
    title_font = ImageFont.truetype(font_path, 35)
    label_font = ImageFont.truetype(font_path, 26)
    tick_font = ImageFont.truetype(font_path, 23)
    draw.text((70, 35), "列集合变化与展示顺序均会造成双向执行翻转", font=title_font, fill="#17365D")
    groups = [
        ("列序打乱 0.6B", 53, 55),
        ("列序打乱 Coder", 97, 103),
        ("E3 换列 0.6B", 25, 18),
        ("E3 换列 Coder", 33, 39),
    ]
    left, top, right, bottom = 380, 115, 1600, 565
    max_v = 110
    for tick in [0, 20, 40, 60, 80, 100]:
        xx = left + tick / max_v * (right - left)
        draw.line((xx, top, xx, bottom), fill="#E3E6E8", width=2)
        draw.text((xx - 12, bottom + 15), str(tick), font=tick_font, fill="#333333")
    bar_h = 34
    for i, (label, win, loss) in enumerate(groups):
        y = top + 55 + i * 100
        draw.text((55, y - 18), label, font=label_font, fill="#333333")
        w1 = win / max_v * (right - left)
        w2 = loss / max_v * (right - left)
        draw.rounded_rectangle((left, y - 28, left + w1, y), radius=8, fill="#59A14F")
        draw.rounded_rectangle((left, y + 9, left + w2, y + 37), radius=8, fill="#E15759")
        draw.text((left + w1 + 12, y - 31), str(win), font=tick_font, fill="#333333")
        draw.text((left + w2 + 12, y + 6), str(loss), font=tick_font, fill="#333333")
    draw.rounded_rectangle((70, 580, 100, 610), radius=5, fill="#59A14F")
    draw.text((112, 580), "错误变正确", font=tick_font, fill="#333333")
    draw.rounded_rectangle((310, 580, 340, 610), radius=5, fill="#E15759")
    draw.text((352, 580), "正确变错误", font=tick_font, fill="#333333")
    img.save(path, quality=95)


def create_assets():
    ASSET_DIR.mkdir(parents=True, exist_ok=True)
    make_flow_figure(ASSET_DIR / "experiment_flow.png")
    make_k_figure(ASSET_DIR / "grast_k_curve.png")
    make_flip_figure(ASSET_DIR / "flip_analysis.png")


def configure_document(doc):
    section = doc.sections[0]
    section.page_width = Inches(8.5)
    section.page_height = Inches(11)
    section.top_margin = Inches(0.60)
    section.bottom_margin = Inches(0.58)
    section.left_margin = Inches(0.70)
    section.right_margin = Inches(0.70)
    section.header_distance = Inches(0.3)
    section.footer_distance = Inches(0.34)

    styles = doc.styles
    normal = styles["Normal"]
    normal.font.name = FONT_CJK
    normal._element.rPr.rFonts.set(qn("w:ascii"), FONT_CJK)
    normal._element.rPr.rFonts.set(qn("w:hAnsi"), FONT_CJK)
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), FONT_CJK)
    normal.font.size = Pt(10.0)
    normal.font.color.rgb = RGBColor(0, 0, 0)
    normal.paragraph_format.line_spacing = 1.06
    normal.paragraph_format.space_after = Pt(2.5)

    title = styles["Title"]
    title.font.name = FONT_CJK
    title._element.rPr.rFonts.set(qn("w:ascii"), FONT_CJK)
    title._element.rPr.rFonts.set(qn("w:hAnsi"), FONT_CJK)
    title._element.rPr.rFonts.set(qn("w:eastAsia"), FONT_CJK)
    title.font.size = Pt(20)
    title.font.bold = True
    title.font.color.rgb = RGBColor(0, 0, 0)
    title.paragraph_format.space_after = Pt(7)
    ppr = title._element.get_or_add_pPr()
    border = ppr.find(qn("w:pBdr"))
    if border is not None:
        ppr.remove(border)

    for name, size in (("Heading 1", 13), ("Heading 2", 11.5)):
        style = styles[name]
        style.font.name = FONT_CJK
        style._element.rPr.rFonts.set(qn("w:ascii"), FONT_CJK)
        style._element.rPr.rFonts.set(qn("w:hAnsi"), FONT_CJK)
        style._element.rPr.rFonts.set(qn("w:eastAsia"), FONT_CJK)
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = RGBColor(0, 0, 0)

    add_page_number(section.footer.paragraphs[0])


def build_document():
    create_assets()
    doc = Document()
    configure_document(doc)

    title = doc.add_paragraph(style="Title")
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    remove_title_border(title)
    set_run_font(title.add_run("小型 Text to SQL 模型中 Schema 选择的非对称错误成本分析"), 20, bold=True)

    english = doc.add_paragraph()
    english.alignment = WD_ALIGN_PARAGRAPH.CENTER
    english.paragraph_format.space_after = Pt(9)
    set_run_font(
        english.add_run("Asymmetric Error Costs of Schema Selection for Small Text-to-SQL Models"),
        11.5,
        bold=True,
        color=TEXT_GRAY,
    )

    meta = doc.add_paragraph()
    meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
    meta.paragraph_format.space_after = Pt(12)
    set_run_font(meta.add_run("论文初稿  2026 年 11 月 6 日"), 9.5, color="666666")

    abstract_head = doc.add_paragraph()
    abstract_head.paragraph_format.keep_with_next = True
    abstract_head.paragraph_format.space_after = Pt(3)
    set_run_font(abstract_head.add_run("摘  要"), 11.5, bold=True)
    add_body(
        doc,
        "Schema linking 决定 Text-to-SQL 生成器能够看到哪些数据库表和列。现有方法通常以列级精度、召回率或固定预算衡量选择质量，但这些中间指标不能直接回答两类错误的下游代价是否对称：一类是保留无关列，另一类是遗漏查询必需列。本文在冻结协议下，对两款本地小模型实施逐题配对干预。BIRD dev 的 1,534 道题用于列序噪声、oracle schema 剂量、GRAST 预算、E3 v1 换列和删除式剪枝分析；Spider dev 的 1,034 道题用于独立复现，并同时采用统一 SQLite 结果集合评分与 Spider 原版执行评测器复核。只改变列展示顺序即可使 Qwen3-0.6B 和 Qwen2.5-Coder-1.5B 分别有 108 和 200 道题发生对错翻转。在 BIRD 上，相对 oracle schema，加入 5 个随机同库干扰列使执行准确率分别下降 1.69 和 6.58 个百分点，删除 1 个必需列则分别下降 9.19 和 13.49 个百分点。Spider 原版评测器下，加入 5 列相对删除 1 列的优势为 16.05 和 12.48 个百分点；在两种干预均精确完成的 958 道题上，数据库成组置信区间均高于零。GRAST 的最优 K 随生成模型变化，E3 v1 的列级改动没有产生稳定执行收益，保守的只删不加剪枝也未获得显著改善。结果表明，在本文模型、公开开发集和随机干扰构造下，Schema 选择具有明显的非对称错误成本，系统设计应优先避免不可恢复的必需列缺失，而不是仅追求更紧凑的输入。",
        indent=False,
        space_after=5,
    )
    kw = doc.add_paragraph()
    kw.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    kw.paragraph_format.space_after = Pt(8)
    r = kw.add_run("关键词  ")
    set_run_font(r, 10.5, bold=True, serif=True)
    set_run_font(kw.add_run("Text-to-SQL  Schema linking  小型语言模型  执行准确率  受控干预"), 10.5, serif=True)

    en_head = doc.add_paragraph()
    en_head.paragraph_format.keep_with_next = True
    en_head.paragraph_format.space_after = Pt(3)
    set_run_font(en_head.add_run("Abstract"), 11.5, bold=True)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.16
    p.paragraph_format.space_after = Pt(4)
    en_text = (
        "Schema linking controls which database elements are visible to a Text-to-SQL generator. "
        "Column-level precision, recall, and fixed schema budgets do not reveal whether false positives and false negatives have symmetric downstream costs. "
        "We conduct paired interventions with two local small language models under a frozen protocol. "
        "On all 1,534 BIRD development questions, we analyze column-order perturbations, oracle-schema dose curves, GRAST budget selection, E3 v1 column exchanges, and deletion-only pruning. "
        "We then replicate the central intervention on all 1,034 Spider development questions using both a uniform SQLite result-set scorer and the original Spider execution evaluator. "
        "Changing only column order flips correctness on 108 and 200 BIRD questions for Qwen3-0.6B and Qwen2.5-Coder-1.5B. "
        "Adding five random in-database distractor columns reduces BIRD execution accuracy by 1.69 and 6.58 percentage points, whereas removing one required column reduces it by 9.19 and 13.49 points. "
        "With the original Spider evaluator, the five-distractor condition exceeds the one-missing-column condition by 16.05 and 12.48 points. "
        "Database-clustered intervals remain positive on the exact-dose subset. "
        "The best GRAST budget is model dependent, while neither E3 v1 nor deletion-only pruning provides stable execution gains. "
        "These results identify an asymmetric risk profile: under the studied settings, irrecoverable schema omissions are more damaging than a moderate amount of random schema noise."
    )
    set_run_font(p.add_run(en_text), 9.6, serif=True)
    key_en = doc.add_paragraph()
    key_en.paragraph_format.space_after = Pt(8)
    set_run_font(key_en.add_run("Keywords  "), 9.6, bold=True)
    set_run_font(key_en.add_run("Text-to-SQL; schema linking; small language models; execution accuracy; controlled intervention"), 9.6)

    add_heading(doc, "1 引言", 1)
    add_body(
        doc,
        "自然语言到 SQL 的转换旨在让用户以自然语言访问关系数据库。跨数据库场景要求模型同时理解问题语义、数据库结构、连接关系、字段含义和查询逻辑。Spider 将跨领域与未见 Schema 泛化引入统一评测框架[1]，BIRD 进一步扩大数据库规模并强调值理解、外部知识和真实数据库内容[2]。随着语言模型能力提高，SQL 生成逐渐从专用语义解析器转向提示驱动或混合式系统，但 Schema 规模仍然直接影响上下文长度、注意力分配和生成稳定性。",
    )
    add_body(
        doc,
        "Schema linking 通常先从完整数据库中选择与问题相关的表和列，再把所选结构交给 SQL 生成器。该设计能够减少输入长度，并减轻生成器从大量无关字段中寻找证据的负担；然而，选择器一旦漏掉查询必需列，下游模型无法直接引用不可见字段。与之相反，保留无关列虽会增加噪声，却仍给生成器留下恢复正确结构的可能。两类错误在检索层面分别表现为假阳性和假阴性，但其执行代价不必相等。",
    )
    add_body(
        doc,
        "许多系统用列级 Precision、Recall、F1 或 Top-K 覆盖率选择 Schema linking 配置。这些指标假设所有列的错误代价可以通过统一计数近似，但最终 SQL 正确性还受到模型容量、字段顺序、提示长度、连接推理和 SQL 语法的共同影响。一个召回率更高的选择器可能因为加入额外干扰而降低执行准确率；一个精度更高的选择器也可能因为遗漏关键连接列而使整条查询失败。因此，单独报告列级指标不足以决定实际系统应采取激进剪枝还是保守保留。",
    )
    add_body(
        doc,
        "本文由一次未达到预设执行准确率门槛的 E3 v1 实验出发，将问题从继续调参转为受控分析。我们不把 oracle schema 当作可部署检索器，而是利用 gold SQL 在只读 SQLite 编译阶段实际访问的物理列构造最小可见 Schema，再分别加入干扰列或移除必需列。由于同一道题、同一生成模型和同一提示模板在不同条件下配对比较，实验能够更直接地量化两类 Schema 错误的相对代价。",
    )
    add_body(doc, "本文围绕以下研究问题展开：", indent=False, keep_next=True)
    add_contribution(doc, "RQ1", "列序稳定性", "当列集合和逐列描述完全不变时，仅改变展示顺序会造成多少执行结果翻转。")
    add_contribution(doc, "RQ2", "非对称剂量效应", "加入不同数量的随机同库干扰列和移除不同数量的必需列，对执行准确率造成何种剂量响应。")
    add_contribution(doc, "RQ3", "真实预算选择", "冻结的 GRAST 列排序在不同 Top-K 预算下如何影响召回与执行准确率，最优 K 是否依赖生成模型。")
    add_contribution(doc, "RQ4", "方法失败解释", "E3 v1 的列交换和删除式剪枝为何没有稳定转化为执行收益。")
    add_contribution(doc, "RQ5", "跨数据集稳健性", "核心非对称关系能否在 Spider 上复现，并在不同执行评分口径下保持方向一致。")
    add_body(doc, "本文的主要贡献包括：", indent=False, keep_next=True)
    add_contribution(doc, "1", "配对干预框架", "在完整 BIRD dev 上分别控制列顺序、干扰列剂量和必需列缺失，使检索错误与生成错误能够在同题条件下比较。")
    add_contribution(doc, "2", "跨数据集与双评分验证", "在冻结条件下完成 Spider 全量复现，并以数据库成组 Bootstrap 与原版评测器复核主要方向。")
    add_contribution(doc, "3", "真实系统解释", "将 oracle 剂量与 GRAST 预算、E3 换列和剪枝负结果联系起来，说明检索指标改善为何不能保证执行改善。")
    add_contribution(doc, "4", "面向小模型的设计证据", "给出召回优先、模型相关预算和保守删除的适用条件，同时明确随机干扰、公开 dev 和同系列模型带来的外推边界。")

    add_heading(doc, "2 相关工作", 1)
    add_heading(doc, "2.1 跨数据库 Text to SQL", 2)
    add_body(
        doc,
        "早期跨数据库 Text-to-SQL 研究主要关注结构编码和语法约束。IRNet 通过中间表示降低自然语言与 SQL 之间的结构差异，并在生成前执行 Schema linking[3]。RAT-SQL 采用关系感知自注意力统一建模问题、表、列和外键关系，突出 Schema 编码与对齐对未见数据库泛化的重要性[4]。BRIDGE 将问题、Schema 和被问题提及的单元格值组织为带标签序列，使预训练编码器建立文本与表结构之间的上下文联系[5]。PICARD 则在自回归解码过程中增量检查 SQL 可接受性，减少无效输出[6]。这些工作分别改善编码、对齐与解码，却没有直接量化假阳性列和假阴性列对小型生成模型的相对代价。",
    )
    add_body(
        doc,
        "BIRD 和 Spider 的任务属性不同。Spider 强调复杂 SQL 与跨数据库 Schema 泛化[1]；BIRD 包含更大数据库和更复杂的值语义，并将执行准确率作为关键指标[2]。本文将 BIRD 作为主分析集，将 Spider 作为预先冻结的独立复现集，目的不是比较两个榜单的绝对分数，而是检验相同受控干预是否产生一致方向。",
    )
    add_heading(doc, "2.2 Schema linking 与预算选择", 2)
    add_body(
        doc,
        "Schema linking 可被视为问题条件下的结构检索。RESDSQL 将 Schema linking 与 SQL 骨架解析解耦，利用排序增强编码器向生成模型注入少量相关结构[7]。LinkAlign 面向大规模、多数据库环境，将数据库检索与 Schema item grounding 分开处理，并通过错误分析强调冗余和歧义 Schema 带来的困难[11]。SchemaGraphSQL 使用外键图和路径搜索识别连接路径[12]，LitE-SQL 则以向量检索和困难负样本区分语义相近但功能无关的列[13]。这些方法共同表明，Schema 选择既是相关性排序问题，也是结构完整性问题。",
    )
    add_body(
        doc,
        "近年来对是否需要 Schema linking 出现新的讨论。Maamari 等人发现，较强模型在上下文允许时能够容忍大量无关结构，因此完全保留 Schema 有时比不完美过滤更安全[9]。Katsogiannis-Meimarakis 等人的系统分析进一步质疑最小 oracle linked schema 是否总是最优表示，并比较多种基于 LLM 的 Schema linking 策略[10]。本文与这些工作互补：我们不使用前沿闭源模型，而是关注本地小模型；不只比较若干选择策略，而是从同一 oracle schema 出发构造嵌套剂量，直接估计缺失与干扰的执行代价曲线。",
    )
    add_heading(doc, "2.3 评测与稳定性分析", 2)
    add_body(
        doc,
        "执行准确率能够接受与 gold SQL 结构不同但结果等价的查询，因此比字符串完全匹配更接近数据库问答目标。然而，不同执行评测器可能对行序、列映射、重复值和解析失败采用不同处理。SQLStructEval 等工作强调执行正确与结构一致并非同一概念，并观察到模型会受到问题改写和 Schema 展示方式影响[14]。本文因此在 Spider 上并列报告统一 SQLite 结果集合评分与原版评测器结果，不混用两种口径的绝对分数，只比较各自内部的配对差。",
    )
    add_body(
        doc,
        "本文的定位不是提出新的 SOTA 生成器，而是给出面向 Schema 选择的实验分析。与仅报告单个检索指标或最终 EX 的研究不同，我们同时记录实际干预剂量、对错翻转、数据库级异质性、评分器分歧和失败方法结果，尝试将“哪些列被看到”与“模型最终是否执行正确”建立可审计的证据链。",
    )

    add_heading(doc, "3 实验设计", 1)
    add_picture(doc, ASSET_DIR / "experiment_flow.png", "图 1  冻结协议下的实验框架", width=6.95)
    add_heading(doc, "3.1 数据集与划分", 2)
    add_body(
        doc,
        "主实验使用 BIRD dev 的全部 1,534 道题和原始 SQLite 数据库。按照数据库与难度分层，在各层内用预定种子生成稳定顺序并交替分配至 A、B 两半，每半 767 道题。A 集仅用于选择 GRAST 的 K 和剪枝规则，B 集用于冻结后的报告。该划分隔离了本研究阶段的预算与规则选择，但 GRAST e38 checkpoint 过去曾根据 BIRD dev 的 ROC AUC 选择，因此 B 集不能被称为完全独立于上游开发过程的测试集。",
    )
    add_body(
        doc,
        "复现实验使用 Spider 1.0 dev 的全部 1,034 道题和 20 个数据库。Spider 条件在查看模型结果之前冻结，不使用其结果选择 K、提示或生成参数。该部分不调用 GRAST，只重复 oracle 加列和漏列干预，以检验核心非对称关系能否跨数据集保持。BIRD 与 Spider 均为公开开发集，本文不将结果表述为未见测试集盲评。",
    )
    add_table(
        doc,
        "表 1  数据集与实验用途",
        ["数据集", "题目数", "数据库数", "主要用途", "评分"],
        [
            ["BIRD dev", "1,534", "11", "主分析  噪声  剂量  K  E3  剪枝", "统一只读 SQLite 结果集合"],
            ["Spider 1.0 dev", "1,034", "20", "独立剂量复现与评分器复核", "统一 SQLite 与原版 Spider"],
        ],
        [1.05, 0.65, 0.72, 2.60, 1.73],
        numeric_cols=(1, 2),
    )
    add_heading(doc, "3.2 模型与生成设置", 2)
    add_body(
        doc,
        "实验只使用服务器已有的 Qwen3-0.6B 和 Qwen2.5-Coder-1.5B-Instruct。两者都能够在本地部署，但参数规模和代码专门化程度不同，适合用于观察 Schema 预算是否需要随生成器变化。新干预统一使用 vLLM、FP16、贪心生成、固定 seed 20261019、关闭 thinking，并限制最多输出 1,024 个 token。所有条件沿用同一 SQL 提示模板与提取规则；问题文本、evidence 和数据库保持不变。空 SQL、生成失败、执行失败和超时均按错误计。",
    )
    add_table(
        doc,
        "表 2  模型与推理配置",
        ["项目", "设置"],
        [
            ["生成模型", "Qwen3-0.6B  Qwen2.5-Coder-1.5B-Instruct"],
            ["部署与精度", "vLLM  FP16  本地权重"],
            ["解码", "贪心生成  固定 seed  关闭 thinking"],
            ["输出上限", "1,024 token"],
            ["执行安全", "只读 SQLite  30 秒超时  异常按错误计"],
            ["外部服务", "不调用 API  不使用远程闭源模型"],
        ],
        [1.45, 5.30],
    )
    add_heading(doc, "3.3 Oracle schema 与干预构造", 2)
    add_body(
        doc,
        "我们不用 SQL 字符串匹配定义 gold 列，而是在只读 SQLite 中编译原始 gold SQL，通过 authorizer 记录执行计划实际访问的物理表和列。这一做法能够处理别名、子查询和同名字段，并把 gold 列定义为完成目标查询所需的物理访问集合。对于 COUNT(*) 等没有显式物理列读取的查询，保留来源表的 table-only 表示。Oracle schema 仅用于实验控制，不是部署时可获得的输入。",
    )
    add_body(
        doc,
        "加列干预从同一数据库的非 gold 物理列中按固定 seed 生成一条嵌套序列，依次请求加入 5、10、20 和 50 列。漏列干预从固定的 gold 列随机序列中移除前 1、2 或 4 列。嵌套设计保证更高剂量包含较低剂量已选择的列。若数据库可用干扰列或 gold 列不足，则使用全部可用列、保留该题，并同时报告请求剂量、平均实际剂量和饱和题数。所有 oracle 剂量条件按列名固定排序，避免把剂量变化与随机列序变化混在一起。",
    )
    add_heading(doc, "3.4 列序噪声  GRAST  E3 与剪枝", 2)
    add_body(
        doc,
        "列序噪声实验以历史 GRAST@256 输入为基准，保持列集合、逐列描述、问题和 evidence 完全相同，只用独立固定 seed 打乱列行。该实验不估计重复采样方差，而是量化一次受控顺序变化造成的对错翻转，为解释后续小幅平均差提供参照。",
    )
    add_body(
        doc,
        "GRAST 是项目中已有且冻结的列排序器，本文不把它作为新方法贡献。我们按排序取前 K 列，K 属于 8、16、24、32、48、64。每个模型仅根据 A 集执行准确率选择 K，若并列则选择更小 K；随后在 B 集生成并评分。E3 v1 是历史固定预算下的列交换方案，本文复盘其相对 GRAST@256 的增删列和执行翻转，但不把历史绝对 EX 与新剂量实验直接相减，因为两批预测的生成设置不同。删除式剪枝在完成前述分析后单独实施，每题最多删除一列，并保护主键、外键和表内唯一可见列。",
    )
    add_heading(doc, "3.5 评分与统计", 2)
    add_body(
        doc,
        "BIRD 主实验采用只读 SQLite 结果集合比较，同题 oracle 预测作为基线。Spider 同时使用两种评分：第一种与 BIRD 一致，忽略结果行顺序并比较结果集合；第二种固定 Spider 官方仓库 commit b7b5b8c 的原版解析和 SELECT 列映射逻辑，只增加只读连接和异常 TEXT 原始字节读取。所有主差值均为同题配对的执行正确率百分点差。每个条件相对 oracle 的区间由题目级 Bootstrap 给出；核心的 +5 对 −1 比较进一步按数据库为重采样单位计算成组区间，以减轻同库题目相关性造成的过度自信。",
    )

    add_heading(doc, "4 BIRD 实验结果", 1)
    add_heading(doc, "4.1 列序噪声", 2)
    add_body(
        doc,
        "1,534 道题的列顺序均实际改变。Qwen3-0.6B 有 53 题由错变对、55 题由对变错，总翻转 108 题；Coder 分别为 97 和 103 题，总翻转 200 题。两模型的平均 EX 仅变化 -0.13 和 -0.39 个百分点，配对 95% 区间均覆盖零。平均分近似抵消并不等于输出稳定：0.6B 和 Coder 分别有 7.04% 和 13.04% 的题目改变了执行正确性。",
    )
    add_table(
        doc,
        "表 3  BIRD 列序噪声结果",
        ["模型", "基准 EX", "打乱后 EX", "错变对", "对变错", "总翻转", "变化及 95% 区间"],
        [
            ["Qwen3-0.6B", "11.86%", "11.73%", "53", "55", "108", "-0.13  [-1.50, 1.24]"],
            ["Qwen2.5-Coder-1.5B", "23.79%", "23.40%", "97", "103", "200", "-0.39  [-2.22, 1.43]"],
        ],
        [1.42, 0.82, 0.86, 0.62, 0.62, 0.65, 1.75],
        numeric_cols=(1, 2, 3, 4, 5, 6),
        font_size=8.7,
    )
    add_picture(doc, ASSET_DIR / "flip_analysis.png", "图 2  列序打乱与 E3 换列均产生双向执行翻转", width=6.85)
    add_body(
        doc,
        "该结果对后续实验有两点含义。第一，任何只有少量净提升的选择方法都应同时报告新增正确和丢失正确，而不能只报告平均 EX。第二，列集合相同并不保证生成器接收到等价信号；对于小模型，展示顺序本身可能改变注意力分配、表连接路径和 SQL 别名使用。本文没有把一次打乱解释为完整的随机性估计，多随机种子顺序实验仍是后续增强项。",
    )
    add_heading(doc, "4.2 Oracle 剂量曲线", 2)
    add_table(
        doc,
        "表 4  BIRD 全量 Oracle 剂量结果",
        ["条件", "实际剂量", "饱和题", "0.6B EX", "0.6B 相对值", "Coder EX", "Coder 相对值"],
        [
            ["Oracle", "0.00", "0", "19.43%", "0.00", "38.33%", "0.00"],
            ["加入 5 列", "4.97", "13", "17.73%", "-1.69", "31.75%", "-6.58"],
            ["加入 10 列", "9.69", "145", "16.10%", "-3.32", "29.53%", "-8.80"],
            ["加入 20 列", "18.60", "208", "14.28%", "-5.15", "27.84%", "-10.50"],
            ["加入 50 列", "41.27", "575", "12.58%", "-6.84", "25.95%", "-12.39"],
            ["删除 1 列", "1.00", "0", "10.23%", "-9.19", "24.84%", "-13.49"],
            ["删除 2 列", "1.99", "11", "5.41%", "-14.02", "14.15%", "-24.19"],
            ["删除 4 列", "3.64", "337", "2.67%", "-16.75", "4.50%", "-33.83"],
        ],
        [1.05, 0.73, 0.66, 0.78, 0.95, 0.82, 0.95],
        numeric_cols=(1, 2, 3, 4, 5, 6),
        font_size=8.6,
    )
    add_picture(doc, SOURCE / "results/dose_curve.png", "图 3  BIRD 中加入干扰列与删除必需列的剂量曲线  阴影为配对 95% 区间", width=6.95)
    add_body(
        doc,
        "两条曲线均随请求剂量增加而下降，但下降速度明显不同。加入 5 个随机干扰列后，0.6B 和 Coder 分别下降 1.69 和 6.58 个百分点；删除 1 个 gold 列后分别下降 9.19 和 13.49 个百分点。直接比较 +5 与 -1，前者在两模型上分别高 7.50 和 6.91 个百分点。以 11 个数据库为重采样单位，95% 区间分别为 [4.04, 10.71] 和 [2.94, 10.56]，总体方向没有因同库相关性而翻转。",
    )
    add_body(
        doc,
        "大剂量端必须结合实际剂量解释。BIRD 的 +50 条件有 575 道题无法加入完整 50 列，平均实际加入 41.27 列；-4 条件有 337 道题可移除的 gold 列不足 4 个。因此图 3 的横轴表示请求剂量，而不是每道题完全相同的实际干预强度。尽管如此，+5 和 -1 的实际剂量几乎完全可达，适合作为核心比较。",
    )
    add_heading(doc, "4.3 排除整表消失后的稳健性", 2)
    add_body(
        doc,
        "在 BIRD 的 -1 条件下，有 40 道题由于被移除的是该表最后一个可见 gold 列，同时失去一张可见表。为检验主趋势是否只是整表消失造成，我们排除这 40 道题，并要求 +5 干扰列实际加满。剩余 1,481 道共同题中，0.6B 的 +5 相对 -1 优势为 7.63 个百分点，95% 区间 [5.81, 9.39]；Coder 的优势为 6.82 个百分点，区间 [4.52, 9.12]。因此，非对称关系并非由少数整表缺失样本单独驱动。该分析仍未控制两类提示的 token 数差异。",
    )
    add_heading(doc, "4.4 GRAST 预算曲线", 2)
    add_picture(doc, ASSET_DIR / "grast_k_curve.png", "图 4  GRAST 在 A 集上的预算曲线  召回单调上升但执行准确率并不同步", width=6.95)
    add_table(
        doc,
        "表 5  GRAST A 集预算结果",
        ["K", "Gold 召回", "0.6B EX", "Coder EX", "平均干扰列"],
        [
            ["8", "72.10%", "12.65%", "22.56%", "4.16"],
            ["16", "85.47%", "11.99%", "23.73%", "10.97"],
            ["24", "90.93%", "12.39%", "23.34%", "17.81"],
            ["32", "94.28%", "12.39%", "22.43%", "24.46"],
            ["48", "97.87%", "11.86%", "21.25%", "36.76"],
            ["64", "99.14%", "12.13%", "22.29%", "46.92"],
        ],
        [0.72, 1.25, 1.20, 1.20, 1.35],
        numeric_cols=(0, 1, 2, 3, 4),
    )
    add_body(
        doc,
        "Gold 列召回率随 K 增加近似单调提高，但执行准确率没有同步增加。A 集中，0.6B 的候选网格最佳值位于 K=8，Coder 位于 K=16。冻结后在 B 集报告，0.6B 的 EX 为 12.39%、gold 列微平均召回为 72.45%；Coder 的 EX 为 23.73%、召回为 84.67%。这说明 K 不是检索器单独决定的常数，而是检索排序与生成器利用能力的联合超参数。由于 K=8 是候选网格下界，本文只称其为所试网格最佳值，不称为全局最优。",
    )
    add_heading(doc, "4.5 E3 v1 换列分析", 2)
    add_body(
        doc,
        "E3 v1 相对 GRAST@256 平均每题加入 1.84 列、移除 2.91 列，共有 1,197 道题的列集合变化。历史 0.6B 预测净增 0.46 个百分点，包含 25 题错变对和 18 题对变错；Coder 净降 0.39 个百分点，包含 33 题错变对和 39 题对变错。两个净差的配对区间都覆盖零。仅改变干扰列而 gold 列不变的 1,071 道题中，Coder 仍有 30 题变对、37 题变错，说明干扰列变化可以双向改变生成结果。",
    )
    add_table(
        doc,
        "表 6  E3 v1 相对 GRAST 的历史执行翻转",
        ["模型", "基准 EX", "E3 EX", "错变对", "对变错", "净变化", "95% 区间"],
        [
            ["Qwen3-0.6B", "11.86%", "12.32%", "25", "18", "+0.46", "[-0.39, 1.30]"],
            ["Qwen2.5-Coder-1.5B", "19.49%", "19.10%", "33", "39", "-0.39", "[-1.56, 0.72]"],
        ],
        [1.42, 0.82, 0.82, 0.67, 0.67, 0.72, 1.25],
        numeric_cols=(1, 2, 3, 4, 5, 6),
        font_size=8.8,
    )
    add_body(
        doc,
        "一个代表案例来自 financial 数据库第 160 题。E3 只把干扰列 trans.amount 换成 disp.type，gold 列集合和 Schema token 数不变。0.6B 的 GRAST SQL 从 account 单表引用不存在的 loan_id，而 E3 SQL 显式连接 account 与 loan，由错变对；Coder 的 GRAST SQL 可执行且正确，E3 SQL 却在外层条件中引用未定义别名，由对变错。同一列交换对不同模型产生相反结果，支持将 E3 改写为行为分析，而不是继续围绕平均列级指标调阈值。",
    )
    add_heading(doc, "4.6 删除式剪枝", 2)
    add_body(
        doc,
        "删除式剪枝在 A 集选择规则后，于 B 集独立评估。0.6B 每题最多删除低分尾部列，净增 0.26 个百分点，95% 区间 [-0.65, 1.17]；Coder 净降 0.13 个百分点，区间 [-1.30, 1.04]。两模型分别误删 37 和 27 个 gold 列，gold 召回下降 0.92 和 0.67 个百分点。该负结果与 oracle 漏列剂量的风险方向一致：即使平均删除数量不大，只要删除错误不可恢复，减少噪声的收益就可能被抵消。",
    )
    add_table(
        doc,
        "表 7  B 集删除式剪枝结果",
        ["模型", "规则", "基准 EX", "剪枝 EX", "净变化及区间", "删除列", "误删 Gold"],
        [
            ["Qwen3-0.6B", "tail25  K=8", "12.39%", "12.65%", "+0.26  [-0.65, 1.17]", "432", "37"],
            ["Qwen2.5-Coder-1.5B", "tail50  K=16", "23.73%", "23.60%", "-0.13  [-1.30, 1.04]", "729", "27"],
        ],
        [1.38, 1.02, 0.78, 0.78, 1.60, 0.63, 0.70],
        numeric_cols=(2, 3, 4, 5, 6),
        font_size=8.7,
    )

    add_heading(doc, "5 Spider 独立复现", 1)
    add_heading(doc, "5.1 复现设置与评分审计", 2)
    add_body(
        doc,
        "Spider 复现沿用 BIRD 的模型、提示、解码、oracle 列定义和嵌套剂量，仅将 evidence 设为空并始终保留 table-only 行。两款模型分别完成 8 个条件，每个条件覆盖 1,034 题，即每个模型产生 8,272 条预测。统一 SQLite 评分下，原 gold SQL 自比较为 1,034/1,034。首次预检发现 wta_1 中两题包含异常 UTF-8 文本；在任何模型评分前，将连接改为返回原始 TEXT 字节，从而保留全部题目。",
    )
    add_body(
        doc,
        "原版 Spider 评测器复核固定官方 commit b7b5b8c 的 evaluation.py 和 process_sql.py，只增加只读数据库连接与异常文本读取。Gold 自比较仍为 1,034/1,034。原版解析器在 0.6B 和 Coder 的 oracle 预测中分别报告 346 和 306 条解析失败；这些记录既可能是 SQL 无效，也可能是原解析器不支持某种合法写法。因此本文不把解析失败直接等同于模型语法错误，而是将原版评分作为独立口径。",
    )
    add_heading(doc, "5.2 主要结果", 2)
    add_table(
        doc,
        "表 8  Spider 全量结果",
        ["评分口径", "模型", "Oracle", "+5", "+5 相对值", "-1", "-1 相对值"],
        [
            ["统一 SQLite", "Qwen3-0.6B", "50.39%", "44.00%", "-6.38", "24.18%", "-26.21"],
            ["统一 SQLite", "Qwen2.5-Coder-1.5B", "69.92%", "63.35%", "-6.58", "42.26%", "-27.66"],
            ["Spider 原版", "Qwen3-0.6B", "41.01%", "34.43%", "-6.58", "18.38%", "-22.63"],
            ["Spider 原版", "Qwen2.5-Coder-1.5B", "58.90%", "47.68%", "-11.22", "35.20%", "-23.69"],
        ],
        [1.08, 1.42, 0.72, 0.72, 0.92, 0.72, 0.92],
        numeric_cols=(2, 3, 4, 5, 6),
        font_size=8.6,
    )
    add_picture(doc, SOURCE / "spider_replication_20261106/dose_curve_official.png", "图 5  Spider 原版执行评测器下的剂量曲线", width=6.95)
    add_body(
        doc,
        "两种评分口径均复现 BIRD 的核心方向。在统一 SQLite 口径下，+5 相对 -1 的全量优势为 19.83 和 21.08 个百分点；在原版 Spider 口径下为 16.05 和 12.48 个百分点。绝对 EX 因评测器处理行序、SELECT 列映射和解析失败的方式不同而不能直接互换，但四组配对比较均显示删除一个必需列比加入五个随机干扰列损失更大。",
    )
    add_heading(doc, "5.3 精确剂量与数据库成组稳健性", 2)
    add_body(
        doc,
        "Spider 中有 36 道题无法加满 5 个干扰列，40 道题没有可移除的 gold 物理列。要求 +5 与 -1 都实际完成后得到 958 道共同题。统一 SQLite 口径下，+5 相对 -1 的优势为 21.50 和 23.07 个百分点，按 20 个数据库成组重采样的 95% 区间分别为 [17.17, 26.39] 和 [18.07, 28.44]。原版评测器下，优势为 17.12 和 13.67 个百分点，区间分别为 [13.07, 21.67] 和 [7.72, 20.23]。",
    )
    add_table(
        doc,
        "表 9  Spider 精确剂量共同题的 +5 相对 -1 比较",
        ["评分口径", "模型", "题数", "差值", "数据库成组 95% 区间", "数据库方向"],
        [
            ["统一 SQLite", "Qwen3-0.6B", "958", "+21.50", "[17.17, 26.39]", "总体为正"],
            ["统一 SQLite", "Qwen2.5-Coder-1.5B", "958", "+23.07", "[18.07, 28.44]", "总体为正"],
            ["Spider 原版", "Qwen3-0.6B", "958", "+17.12", "[13.07, 21.67]", "19 正 1 持平"],
            ["Spider 原版", "Qwen2.5-Coder-1.5B", "958", "+13.67", "[7.72, 20.23]", "16 正 2 负 2 持平"],
        ],
        [1.08, 1.42, 0.55, 0.70, 1.55, 1.28],
        numeric_cols=(2, 3, 4),
        font_size=8.6,
    )
    add_body(
        doc,
        "Spider 的 table-only 行始终保留，因此 -1 不会造成整张表从提示中消失。数据库级方向也大体一致：原版口径下，0.6B 在 19 个数据库为正、1 个持平；Coder 在 16 个为正、2 个为负、2 个持平。该结果使 BIRD 上可能存在的整表缺失混杂因素得到进一步控制。",
    )
    add_heading(doc, "5.4 评分器分歧", 2)
    add_body(
        doc,
        "两种评分器在 oracle 条件下对 0.6B 和 Coder 分别有 115 和 180 道题判定不同。统一 SQLite 评分忽略结果行顺序，将结果视为行集合；原版评测器根据 SQL 解析得到的 SELECT 列映射比较结果，并保留结果顺序。本文因此把评分器一致的方向视为稳健性证据，而不将某一口径的绝对值解释为模型真实能力上限。更严格的后续工作应同时检查 SQL 有效性、结构等价和执行结果，而不是依赖单一数值。",
    )

    add_heading(doc, "6 讨论", 1)
    add_heading(doc, "6.1 Schema 选择具有非对称风险", 2)
    add_body(
        doc,
        "BIRD 与 Spider 的受控结果共同支持一个限定性结论：对本文两款本地小模型，在随机同库干扰列和当前 Schema 表示下，遗漏必需列的执行损失明显大于保留少量干扰列。该现象可以从可恢复性解释。干扰列增加了候选空间，但正确列仍然可见，生成模型仍有机会根据问题和字段语义选择正确路径；必需列一旦不可见，模型只能猜测不存在的字段、改写查询目标或绕过关键连接，错误通常不可恢复。",
    )
    add_body(
        doc,
        "这一结论不是“所有干扰都无害”。Coder 在 BIRD 上加入 5 列已下降 6.58 个百分点，Spider 原版评分下下降 11.22 个百分点；随着剂量增加，两模型准确率继续降低。本文的主张是相对风险不对称，而不是干扰成本为零。困难近义列、同类型字段和外键邻接字段可能比随机列更危险，当前实验不能替代这类评测。",
    )
    add_heading(doc, "6.2 Recall 不能脱离生成模型解释", 2)
    add_body(
        doc,
        "GRAST 曲线展示了中间指标与下游结果的断层。K 从 8 增加至 64 时，gold 列召回由约 72% 提高至 99%，但 0.6B 的 EX 基本在 12% 附近波动，Coder 则在 K=16 达到峰值后下降。更高召回降低了必需列缺失风险，同时也增加干扰列和提示长度；两种效应由生成模型能力共同决定。因此，选择器不应只在列级验证集上优化 F1 或 Recall，而应在与实际生成器绑定的执行评测中选择预算。",
    )
    add_heading(doc, "6.3 列顺序是被忽略的实验变量", 2)
    add_body(
        doc,
        "只改变列顺序就产生 108 和 200 道题的对错翻转，且正负翻转接近抵消。若研究只报告一次运行的平均 EX，可能把顺序引起的偶然波动误认为选择策略收益。对于小模型，建议固定 Schema 排序、公开排序规则，并在关键对比中加入多个顺序种子或翻转分析。对于集合预测任务，也应避免把任意序列顺序当作唯一监督目标。",
    )
    add_heading(doc, "6.4 E3 与剪枝负结果的意义", 2)
    add_body(
        doc,
        "E3 v1 的列级变化没有稳定改善执行准确率，删除式剪枝也没有获得显著正收益。这些结果不等于 Schema linking 无用，而是表明选择器的局部指标改善可能被生成器敏感性抵消。负结果提供了实际设计约束：当被删除字段无法在生成阶段重新检索时，剪枝策略应当具有很高的保留置信度；若无法可靠识别低风险删除，保留少量冗余可能更合适。",
    )
    add_heading(doc, "6.5 对系统设计的启示", 2)
    add_body(doc, "根据现有证据，可以提出四项工程建议：", indent=False, keep_next=True)
    add_contribution(doc, "1", "召回优先但不追求无限预算", "在小模型系统中先避免必需列缺失，再通过模型绑定的执行验证控制干扰规模。")
    add_contribution(doc, "2", "按模型选择 K", "不同生成器对 Schema 噪声和上下文长度的容忍度不同，不能共享未经验证的固定预算。")
    add_contribution(doc, "3", "保留恢复通道", "若系统采用激进剪枝，应允许生成器二次检索、全 Schema 回退或双路径候选，以减轻不可恢复漏列。")
    add_contribution(doc, "4", "同时审计翻转和平均分", "对小幅增益必须报告错变对、对变错、置信区间和数据库异质性，避免被近似抵消的波动误导。")
    add_body(
        doc,
        "这些建议与强模型可以容忍更多 Schema 的观察[9]以及近期双 Schema 路径的研究方向一致，但本文证据仅覆盖两款小模型。对于大上下文、高参数模型，干扰与遗漏的临界点可能明显不同；对于企业级超大 Schema，完整输入又可能因上下文成本不可行。因此，本文更适合作为风险建模依据，而不是统一的 K 值或通用剪枝规则。",
    )

    add_heading(doc, "7 有效性威胁与局限性", 1)
    add_table(
        doc,
        "表 10  主要有效性威胁及本文处理",
        ["类型", "威胁", "本文处理与剩余边界"],
        [
            ["构造有效性", "Oracle 列依赖 gold SQL", "使用 SQLite authorizer 记录物理访问，减少字符串解析歧义；部署时无法获得 oracle。"],
            ["干预真实性", "随机干扰可能比真实近义列容易", "使用同库真实物理列并报告剂量；尚未覆盖同名、同类型和语义困难负样本。"],
            ["内部有效性", "列序本身引起生成波动", "单独测量顺序噪声并报告双向翻转；尚需多个顺序种子。"],
            ["选择偏差", "GRAST checkpoint 曾使用 BIRD dev", "A/B 只隔离本研究 K 与剪枝选择，不声称上游完全独立。"],
            ["外部有效性", "仅两款同系列小模型", "在两参数规模和代码模型间比较；不外推至闭源或大参数模型。"],
            ["数据外推", "两个数据集均为公开 dev", "Spider 条件预先冻结并作独立复现；不称盲测或生产表现。"],
            ["统计推断", "数据库数量有限", "核心比较采用数据库成组 Bootstrap；BIRD 11 库和 Spider 20 库仍限制总体外推。"],
            ["评分有效性", "执行评分器判定不一致", "Spider 同时报告两种口径，只比较各自内部配对方向。"],
        ],
        [1.03, 2.08, 3.65],
        font_size=8.7,
    )
    add_body(
        doc,
        "模型范围是最主要的外部有效性限制。Qwen3-0.6B 与 Qwen2.5-Coder-1.5B 都属于 Qwen 系列，观察到的模型差异不能替代跨架构比较。本文遵守只使用本地已有模型的实验约束，因此没有调用商业 API。后续若扩大投稿证据，优先级最高的是增加不同架构的本地模型，而不是继续在同一模型上细调阈值。",
    )
    add_body(
        doc,
        "干扰构造是第二个关键限制。随机同库列能够提供可重复的剂量曲线，却无法代表真实检索器最容易混淆的困难负样本。名称近似、数据类型相同、同表字段和外键邻接字段可能产生更强干扰。当前结论应写成“随机干扰条件下的非对称成本”，不应扩大为“任何干扰列都比漏列安全”。",
    )
    add_body(
        doc,
        "BIRD 与 Spider 的剂量都存在饱和，尤其是 +50 和 -4。本文保留全部题并公开实际剂量，使结果反映真实数据库可供干预的结构；但大剂量点不再是完全一致的处理强度。核心结论主要依赖几乎完全可达的 +5 和 -1，以及 Spider 的 958 题精确剂量共同集。",
    )

    add_heading(doc, "8 结论", 1)
    add_body(
        doc,
        "本文在 BIRD 与 Spider 的完整开发集上，以两款本地小模型研究 Schema 选择错误如何影响 Text-to-SQL 执行准确率。受控剂量实验显示，删除一个查询必需列造成的损失显著大于加入五个随机同库干扰列；该方向在两种 Spider 执行评分口径和数据库成组分析中保持一致。列序实验进一步说明平均 EX 会掩盖大量双向翻转，GRAST 曲线表明 Recall 与最终执行准确率并不同步，E3 v1 和删除式剪枝的负结果则揭示了激进过滤的实际风险。",
    )
    add_body(
        doc,
        "这些结果支持一种更保守的 Schema 选择原则：在无法恢复被删字段的小模型系统中，应首先控制必需列缺失，再以模型绑定的执行评测选择可接受的干扰预算。本文不提出新的通用选择算法，也不声称随机干扰结论能够覆盖困难语义负样本。进一步工作需要加入困难干扰列、多顺序种子、不同架构模型和独立测试环境，从而判断非对称成本曲线在更广泛系统中的稳定程度。",
    )

    add_heading(doc, "参考文献", 1)
    references = [
        "T. Yu, R. Zhang, K. Yang, et al. Spider: A Large-Scale Human-Labeled Dataset for Complex and Cross-Domain Semantic Parsing and Text-to-SQL Task. EMNLP, 2018, pp. 3911-3921. DOI: 10.18653/v1/D18-1425.",
        "J. Li, B. Hui, G. Qu, et al. Can LLM Already Serve as A Database Interface? A BIg Bench for Large-Scale Database Grounded Text-to-SQLs. Advances in Neural Information Processing Systems 36, 2023. DOI: 10.52202/075280-1835.",
        "J. Guo, Z. Zhan, Y. Gao, et al. Towards Complex Text-to-SQL in Cross-Domain Database with Intermediate Representation. ACL, 2019, pp. 4524-4535. DOI: 10.18653/v1/P19-1444.",
        "B. Wang, R. Shin, X. Liu, O. Polozov, and M. Richardson. RAT-SQL: Relation-Aware Schema Encoding and Linking for Text-to-SQL Parsers. ACL, 2020, pp. 7567-7578. DOI: 10.18653/v1/2020.acl-main.677.",
        "X. V. Lin, R. Socher, and C. Xiong. Bridging Textual and Tabular Data for Cross-Domain Text-to-SQL Semantic Parsing. Findings of EMNLP, 2020, pp. 4870-4888. DOI: 10.18653/v1/2020.findings-emnlp.438.",
        "T. Scholak, N. Schucher, and D. Bahdanau. PICARD: Parsing Incrementally for Constrained Auto-Regressive Decoding from Language Models. EMNLP, 2021, pp. 9895-9901. DOI: 10.18653/v1/2021.emnlp-main.779.",
        "H. Li, J. Zhang, C. Li, and H. Chen. RESDSQL: Decoupling Schema Linking and Skeleton Parsing for Text-to-SQL. AAAI, 2023, 37(11): 13067-13075. DOI: 10.1609/aaai.v37i11.26535.",
        "M. Pourreza and D. Rafiei. DIN-SQL: Decomposed In-Context Learning of Text-to-SQL with Self-Correction. Advances in Neural Information Processing Systems 36, 2023. DOI: 10.52202/075280-1577.",
        "K. Maamari, F. Abubaker, D. Jaroslawicz, and A. Mhedhbi. The Death of Schema Linking? Text-to-SQL in the Age of Well-Reasoned Language Models. arXiv:2408.07702, 2024.",
        "G. Katsogiannis-Meimarakis, K. Mirylenka, P. Scotton, F. Fusco, and A. Labbi. In-depth Analysis of LLM-based Schema Linking. EDBT, 2026, pp. 117-130. DOI: 10.48786/edbt.2026.11.",
        "Y. Wang, P. Liu, and X. Yang. LinkAlign: Scalable Schema Linking for Real-World Large-Scale Multi-Database Text-to-SQL. EMNLP, 2025, pp. 977-991. DOI: 10.18653/v1/2025.emnlp-main.51.",
        "A. Safdarian, M. Mohammadi, E. J. Bashirloo, M. S. Naderi, and H. Faili. SchemaGraphSQL: Efficient Schema Linking with Pathfinding Graph Algorithms for Text-to-SQL on Large-Scale Databases. Findings of EACL, 2026, pp. 2585-2599. DOI: 10.18653/v1/2026.findings-eacl.134.",
        "S. Piao, J. Lee, and S. Park. LitE-SQL: A Lightweight and Efficient Text-to-SQL Framework with Vector-based Schema Linking and Execution-Guided Self-Correction. Findings of EACL, 2026, pp. 3593-3608. DOI: 10.18653/v1/2026.findings-eacl.186.",
        "Y. Zhou, F. Zhang, Z. Guo, et al. SQLStructEval: Structural Evaluation of LLM Text-to-SQL Generation. Findings of AACL, 2026.",
        "T. Yu et al. Spider Official Evaluation Code, commit b7b5b8c. https://github.com/taoyds/spider, accessed 2026-11-06.",
    ]
    for idx, ref in enumerate(references, start=1):
        add_reference(doc, idx, ref)

    add_heading(doc, "附录 A 完整实验矩阵", 1)
    add_body(
        doc,
        "BIRD 新实验包括 1 个列序条件、8 个 oracle 剂量条件和按模型选择后的 GRAST B 集条件；历史分析另包含 GRAST@256 与 E3@256 对照。Spider 对每个模型运行 Oracle、+5、+10、+20、+50、-1、-2、-4 共 8 个条件，每模型 8,272 条预测。所有汇总均可回溯到逐题 JSON 或 JSONL 记录，冻结清单保存输入和关键脚本哈希。",
    )
    add_table(
        doc,
        "表 A1  实验矩阵与证据类型",
        ["模块", "条件", "选择规则", "报告内容"],
        [
            ["BIRD 列序", "原顺序  固定随机顺序", "无调参", "EX  双向翻转  配对区间"],
            ["BIRD Oracle", "0  +5  +10  +20  +50  -1  -2  -4", "嵌套固定序列", "实际剂量  饱和题  EX  区间"],
            ["GRAST", "K=8 16 24 32 48 64", "A 选 K  B 报告", "EX  Recall  干扰列数"],
            ["E3 v1", "GRAST@256 对 E3@256", "历史冻结", "增删列  Gold 变化  执行翻转"],
            ["剪枝", "每题最多删除一列", "A 选规则  B 报告", "净 EX  误删 Gold  区间"],
            ["Spider", "Oracle  +5  +10  +20  +50  -1  -2  -4", "结果前冻结", "双评分  精确剂量  数据库成组"],
        ],
        [1.10, 2.35, 1.35, 1.95],
        font_size=8.7,
    )
    add_heading(doc, "附录 B 可复现性清单", 1)
    checklist = [
        "数据范围  BIRD dev 1,534 题  Spider dev 1,034 题  不缩题。",
        "模型范围  Qwen3-0.6B 与 Qwen2.5-Coder-1.5B-Instruct  本地运行。",
        "生成参数  vLLM FP16  贪心  固定 seed  关闭 thinking  1,024 token 上限。",
        "输入冻结  保存题目映射、变体定义、输入哈希和脚本哈希。",
        "执行安全  SQLite 只读连接  30 秒超时  异常和空 SQL 计错。",
        "剂量审计  同时报告请求剂量、平均实际剂量、饱和题和共同可达题集。",
        "统计口径  同题配对差  题目级 Bootstrap  核心比较增加数据库成组 Bootstrap。",
        "评分审计  Spider Gold 自比较  双评分器  原版解析失败与逐题分歧记录。",
        "选择隔离  GRAST 与剪枝仅在 A 集选择  B 集报告  明确上游 checkpoint 限制。",
        "开放边界  公开 dev 非盲测  随机干扰非困难负样本  两款同系列小模型。",
    ]
    for i, item in enumerate(checklist, start=1):
        add_contribution(doc, str(i), "", item)

    add_heading(doc, "附录 C 结果解释边界", 1)
    add_body(
        doc,
        "本文证据足以支持“在当前两款本地小模型、BIRD 与 Spider 开发集、随机同库干扰列和既定提示表示下，遗漏一个必需列的平均执行代价高于加入五个干扰列”。本文证据不支持以下更强说法：所有模型都应输入完整 Schema；任何干扰列都比漏列无害；GRAST 的 K=8 或 K=16 可直接迁移到其他数据库；E3 永远无效；删除式剪枝在任何恢复机制下都无效。投稿时应保持这一边界，避免把稳定的局部现象扩写为未经验证的普遍规律。",
    )
    add_body(
        doc,
        "若继续增强论文，最优先的三项实验是困难干扰列、多顺序种子和自然检索错误对齐。困难干扰应覆盖同表同类型、名称近似、外键邻接和语义相关列；顺序实验至少使用三个固定种子并报告翻转方差；自然错误对齐则应把 GRAST 的实际假阳性和假阴性映射到 oracle 剂量曲线。上述内容目前属于后续计划，未被写入本文已完成结果。",
    )

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    doc.core_properties.title = "小型 Text to SQL 模型中 Schema 选择的非对称错误成本分析"
    doc.core_properties.subject = "Text-to-SQL Schema linking analysis"
    doc.core_properties.keywords = "Text-to-SQL; Schema linking; execution accuracy; small language model"
    doc.core_properties.author = ""
    doc.core_properties.last_modified_by = ""
    doc.save(OUTPUT)
    return OUTPUT


if __name__ == "__main__":
    print(build_document())

