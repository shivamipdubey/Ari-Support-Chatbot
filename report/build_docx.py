"""Build docs/Group2_Ari_Final_Report.docx from report/report_source.md.

Run from the repository root:  python report/build_docx.py   (needs python-docx and Pillow; see report/requirements.txt)
The Markdown file is the single source of the text. Links whose URL appears in the References list get a [n] citation.
"""
import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "report" / "report_source.md"
OUT = ROOT / "docs" / "Group2_Ari_Final_Report.docx"
BLUE, GREY = RGBColor(0x1F, 0x3A, 0x68), RGBColor(0x55, 0x55, 0x55)
TEAM = ["Shivam Indraprasad Dubey", "Kasin Wasuwanich", "Jialin Wang", "Shuaiqi Xu", "Yuang Dai", "Yun-Tang Lin",
        "Zhengyuan Xie"]
INLINE = re.compile(r"\*\*(.+?)\*\*|`([^`]+)`|\[([^\]]+)\]\((https?://[^)\s]+)\)|\*([^*\s][^*]*?)\*")


def field(paragraph, code):
    """Insert a Word field (PAGE, TOC ...) that Word fills in when the document opens."""
    run = paragraph.add_run()
    for tag, text in (("begin", None), (None, code), ("separate", None), ("end", None)):
        if tag:
            el = OxmlElement("w:fldChar")
            el.set(qn("w:fldCharType"), tag)
        else:
            el = OxmlElement("w:instrText")
            el.set(qn("xml:space"), "preserve")
            el.text = text
        run._r.append(el)


def hyperlink(paragraph, text, url, size=None):
    rid = paragraph.part.relate_to(url, "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink",
                                   is_external=True)
    h = OxmlElement("w:hyperlink")
    h.set(qn("r:id"), rid)
    r, rpr = OxmlElement("w:r"), OxmlElement("w:rPr")
    for tag, val in (("w:color", "1F5FBF"), ("w:u", "single")):
        e = OxmlElement(tag)
        e.set(qn("w:val"), val)
        rpr.append(e)
    if size:
        sz = OxmlElement("w:sz")
        sz.set(qn("w:val"), str(int(size * 2)))
        rpr.append(sz)
    t = OxmlElement("w:t")
    t.set(qn("xml:space"), "preserve")
    t.text = text
    r.append(rpr), r.append(t), h.append(r)
    paragraph._p.append(h)


def add_inline(p, text, refs, size=None, cite=True):
    pos = 0
    for m in INLINE.finditer(text):
        if m.start() > pos:
            r = p.add_run(text[pos:m.start()])
            r.font.size = Pt(size) if size else None
        bold, code, ltext, url, ital = m.groups()
        if bold is not None:
            add_inline_bold(p, bold, refs, size)
        elif code is not None:
            r = p.add_run(code)
            r.font.name, r.font.size = "Consolas", Pt((size or 11) - 1.5)
            r._element.rPr.rFonts.set(qn("w:eastAsia"), "Consolas")
        elif url is not None:
            hyperlink(p, ltext, url, size)
            if cite and url in refs:
                r = p.add_run(f" [{refs[url]}]")
                r.font.size = Pt(size) if size else None
        else:
            r = p.add_run(ital)
            r.italic, r.font.size = True, Pt(size) if size else None
        pos = m.end()
    if pos < len(text):
        r = p.add_run(text[pos:])
        r.font.size = Pt(size) if size else None


def add_inline_bold(p, text, refs, size):
    start = len(p.runs)
    add_inline(p, text, refs, size)
    for r in p.runs[start:]:
        r.bold = True


def shade(cell, hex_fill):
    tcpr = cell._tc.get_or_add_tcPr()
    sh = OxmlElement("w:shd")
    sh.set(qn("w:val"), "clear"), sh.set(qn("w:color"), "auto"), sh.set(qn("w:fill"), hex_fill)
    tcpr.append(sh)


def repeat_header(row):
    trpr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:tblHeader")
    el.set(qn("w:val"), "true")
    trpr.append(el)


def add_table(doc, rows, refs):
    cells = [[c.strip() for c in r.strip().strip("|").split("|")] for r in rows]
    cells = [c for c in cells if not all(re.fullmatch(r":?-{3,}:?", x) for x in c)]
    ncol = len(cells[0])
    t = doc.add_table(rows=0, cols=ncol)
    t.style, t.alignment = "Table Grid", WD_TABLE_ALIGNMENT.CENTER
    for i, row in enumerate(cells):
        tr = t.add_row()
        for j in range(ncol):
            c = tr.cells[j]
            p = c.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            add_inline(p, row[j] if j < len(row) else "", refs, size=9)
            if i == 0:
                shade(c, "DCE6F2")
                for r in p.runs:
                    r.bold = True
        if i == 0:
            repeat_header(tr)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


FIG = [0]


def add_image(doc, caption, path):
    img = ROOT / path
    w, h = Image.open(img).size
    width = 6.5 if w / h > 0.85 else 4.6  # tall chat screenshots stay narrower
    width = min(width, 8.3 * w / h)        # never taller than 8.3 in
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(img), width=Inches(width))
    FIG[0] += 1
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = cap.add_run(f"Figure {FIG[0]}. ")
    r.bold, r.font.size, r.font.color.rgb = True, Pt(9), GREY
    r = cap.add_run(caption.removeprefix("Figure: "))
    r.font.size, r.font.color.rgb = Pt(9), GREY


def styles(doc):
    st = doc.styles
    st["Normal"].font.name, st["Normal"].font.size = "Calibri", Pt(11)
    st["Normal"].element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
    st["Normal"].paragraph_format.space_after = Pt(6)
    st["Normal"].paragraph_format.line_spacing = 1.15
    for name, size, before in (("Heading 1", 16, 18), ("Heading 2", 13, 12), ("Title", 28, 0)):
        s = st[name]
        s.font.name, s.font.size, s.font.bold, s.font.color.rgb = "Calibri", Pt(size), True, BLUE
        s.element.rPr.rFonts.set(qn("w:asciiTheme"), "") if False else None
        rf = s.element.rPr.rFonts
        for a in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
            rf.set(qn(a), "Calibri")
        for a in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
            rf.attrib.pop(qn(a), None)
        s.paragraph_format.space_before, s.paragraph_format.space_after = Pt(before), Pt(6)
        s.paragraph_format.keep_with_next = True


def toc(doc, entries):
    """TOC field whose shown result is the heading list (no page numbers); Word's Update Field adds them."""
    def fc(tag):
        el = OxmlElement("w:fldChar")
        el.set(qn("w:fldCharType"), tag)
        return el
    paras = []
    for level, text in entries:
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(1)
        p.paragraph_format.left_indent = Inches(0.3 * (level - 1))
        paras.append((p, text, level))
    first = paras[0][0].add_run()
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = r'TOC \o "1-2" \h \z \u'
    first._r.append(fc("begin")), first._r.append(instr), first._r.append(fc("separate"))
    for p, text, level in paras:
        r = p.add_run(text)
        r.font.size, r.bold = Pt(10.5 if level == 1 else 9.5), level == 1
    paras[-1][0].add_run()._r.append(fc("end"))


def headings(text):
    out, h1, h2 = [], 0, 0
    for ln in text.split("\n"):
        if ln.startswith("## "):
            h1, h2 = h1 + 1, 0
            out.append((1, ln[3:] if ln.strip() == "## References" else f"{h1}. {ln[3:]}"))
        elif ln.startswith("### "):
            h2 += 1
            out.append((2, f"{h1}.{h2} {ln[4:]}"))
    return out


def title_page(doc, entries):
    for _ in range(5):
        doc.add_paragraph()
    p = doc.add_paragraph(style="Title")
    p.add_run("Ari: A Student Support Chatbot")
    p = doc.add_paragraph()
    r = p.add_run("Final project report")
    r.font.size, r.font.color.rgb = Pt(16), GREY
    doc.add_paragraph()
    for line in ("Group 2, AAI 6660 Chatbot Architecture, Northeastern University, Fall 2026",
                 "Corporate partner: Howie Gerver    Professor: Fred Bernardin", "", "Team: " + ", ".join(TEAM), "",
                 "11 December 2026", "Covers the code through commit c930059 (after release candidate rc4), "
                 "the Phase 9 persona experiment and the repository cleanup"):
        p = doc.add_paragraph()
        r = p.add_run(line)
        r.font.size = Pt(11)
    p = doc.add_paragraph()
    p.add_run().add_break(WD_BREAK.PAGE)
    h = doc.add_paragraph(style="Heading 1")
    h.add_run("Contents")
    toc(doc, [e for e in entries if e[0] == 1])
    note = doc.add_paragraph()
    r = note.add_run("To add page numbers to this list in Word, right-click it and choose Update Field.")
    r.italic, r.font.size, r.font.color.rgb = True, Pt(9), GREY
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def footer(doc):
    for s in doc.sections:
        p = s.footer.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run("Group 2, Ari final report    Page ")
        r.font.size = Pt(8)
        field(p, "PAGE")


def main():
    text = SRC.read_text()
    ref_block = text[text.index("## References"):]
    refs = {m.group(2): int(m.group(1)) for m in re.finditer(r"^(\d+)\. .*?\]\((https?://[^)\s]+)\)", ref_block, re.M)}
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Inches(8.5), Inches(11)
    for side in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
        setattr(sec, side, Inches(1))
    styles(doc)
    title_page(doc, headings(text))
    lines, i, h1, h2, in_refs, para = text.split("\n"), 0, 0, 0, False, []

    def flush():
        if para:
            add_inline(doc.add_paragraph(), " ".join(para), refs, cite=not in_refs)
            para.clear()

    while i < len(lines):
        ln = lines[i]
        s = ln.strip()
        if s.startswith("```"):
            flush()
            i += 1
            while not lines[i].strip().startswith("```"):
                p = doc.add_paragraph()
                p.paragraph_format.space_after, p.paragraph_format.left_indent = Pt(0), Inches(0.2)
                r = p.add_run(lines[i])
                r.font.name, r.font.size = "Consolas", Pt(8)
                r._element.rPr.rFonts.set(qn("w:eastAsia"), "Consolas")
                i += 1
        elif s.startswith("# "):
            pass  # the title is on the title page
        elif s.startswith("## "):
            flush()
            in_refs = s == "## References"
            h1, h2 = h1 + 1, 0
            head = s[3:] if in_refs else f"{h1}. {s[3:]}"
            if h1 > 1:
                doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
            doc.add_paragraph(head, style="Heading 1")
        elif s.startswith("### "):
            flush()
            h2 += 1
            doc.add_paragraph(f"{h1}.{h2} {s[4:]}", style="Heading 2")
        elif s.startswith("|"):
            flush()
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append(lines[i])
                i += 1
            add_table(doc, rows, refs)
            continue
        elif m := re.fullmatch(r"!\[(.*)\]\((.+)\)", s):
            flush()
            add_image(doc, m.group(1), m.group(2))
        elif m := re.match(r"- \[( |x)\] (.*)", s):
            flush()
            p = doc.add_paragraph(style="List Bullet")
            add_inline(p, ("☑ " if m.group(1) == "x" else "☐ ") + m.group(2), refs)
        elif s.startswith("- "):
            flush()
            add_inline(doc.add_paragraph(style="List Bullet"), s[2:], refs, cite=not in_refs)
        elif m := re.match(r"(\d+)\. (.*)", s):
            flush()
            p = doc.add_paragraph()
            p.paragraph_format.left_indent, p.paragraph_format.first_line_indent = Inches(0.35), Inches(-0.3)
            p.add_run(f"{m.group(1)}.\t" if not in_refs else f"[{m.group(1)}]\t")
            add_inline(p, m.group(2), refs, size=10 if in_refs else None, cite=not in_refs)
        elif not s:
            flush()
        else:
            para.append(s)
        i += 1
    flush()
    footer(doc)
    OUT.parent.mkdir(exist_ok=True)
    doc.save(OUT)
    print(f"wrote {OUT.relative_to(ROOT)}: {FIG[0]} figures, {len(refs)} references")
    used = set(re.findall(r"\]\((https?://[^)\s]+)\)", text[:text.index('## References')]))
    print("links in the text with no reference entry:", len(used - set(refs)))


if __name__ == "__main__":
    main()
