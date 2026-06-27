import io

from docx import Document
from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH


def export_docx(title: str, content: str, company_name: str) -> bytes:
    doc = Document()
    style = doc.styles["Normal"]
    style.font.size = Pt(12)
    style.font.name = "Arial"

    heading = doc.add_heading(title, level=1)
    heading.alignment = WD_ALIGN_PARAGRAPH.RIGHT

    for line in content.split("\n"):
        line = line.strip()
        if not line:
            continue
        if line.startswith("# "):
            h = doc.add_heading(line[2:], level=1)
            h.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        elif line.startswith("## "):
            h = doc.add_heading(line[3:], level=2)
            h.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        elif line.startswith("### "):
            h = doc.add_heading(line[4:], level=3)
            h.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        else:
            p = doc.add_paragraph(line)
            p.alignment = WD_ALIGN_PARAGRAPH.RIGHT

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def export_txt(title: str, content: str) -> bytes:
    text = f"{title}\n{'=' * len(title)}\n\n{content}"
    return text.encode("utf-8")
