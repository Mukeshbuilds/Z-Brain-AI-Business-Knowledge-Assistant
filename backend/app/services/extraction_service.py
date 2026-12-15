import io
import re
from dataclasses import dataclass
from typing import List, Optional

import docx
import pymupdf  # PyMuPDF
import openpyxl


@dataclass
class ExtractedSegment:
    text: str
    page_number: Optional[int] = None
    section_name: Optional[str] = None


def clean_text(raw: str) -> str:
    text = raw.replace("\x00", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract_pdf(data: bytes) -> List[ExtractedSegment]:
    segments: List[ExtractedSegment] = []
    with pymupdf.open(stream=data, filetype="pdf") as doc:
        for idx, page in enumerate(doc, start=1):
            text = clean_text(page.get_text("text"))
            if text:
                first_line = next((ln.strip() for ln in text.splitlines() if ln.strip()), None)
                section = first_line[:100] if first_line else f"Page {idx}"
                segments.append(ExtractedSegment(text=text, page_number=idx, section_name=section))
    return segments


def extract_docx(data: bytes) -> List[ExtractedSegment]:
    document = docx.Document(io.BytesIO(data))
    segments: List[ExtractedSegment] = []
    current_section = "General"
    buffer: List[str] = []
    approx_page = 1
    char_counter = 0

    def flush() -> None:
        nonlocal buffer
        joined = clean_text("\n".join(buffer))
        if joined:
            segments.append(
                ExtractedSegment(text=joined, page_number=approx_page, section_name=current_section)
            )
        buffer = []

    for block in _iter_docx_blocks(document):
        if isinstance(block, docx.text.paragraph.Paragraph):
            text = block.text.strip()
            if not text:
                continue
            style_name = (block.style.name or "").lower() if block.style else ""
            if style_name.startswith("heading"):
                flush()
                current_section = text[:120]
            else:
                buffer.append(text)
                char_counter += len(text)
                if char_counter >= 2200:
                    flush()
                    approx_page += 1
                    char_counter = 0
        elif isinstance(block, docx.table.Table):
            rows_text = []
            headers: List[str] = []
            for r_idx, row in enumerate(block.rows):
                cells = [clean_text(c.text).replace("\n", " ") for c in row.cells]
                if r_idx == 0:
                    headers = cells
                    rows_text.append(" | ".join(cells))
                else:
                    if headers and len(headers) == len(cells):
                        paired = [f"{h}: {v}" if h else v for h, v in zip(headers, cells)]
                        rows_text.append(" ; ".join(paired))
                    else:
                        rows_text.append(" | ".join(cells))
            if rows_text:
                buffer.append("\n".join(rows_text))

    flush()
    return segments


def _iter_docx_blocks(document: docx.document.Document):
    from docx.oxml.table import CT_Tbl
    from docx.oxml.text.paragraph import CT_P
    from docx.table import Table
    from docx.text.paragraph import Paragraph

    for child in document.element.body.iterchildren():
        if isinstance(child, CT_P):
            yield Paragraph(child, document)
        elif isinstance(child, CT_Tbl):
            yield Table(child, document)


def extract_xlsx(data: bytes) -> List[ExtractedSegment]:
    wb = openpyxl.load_workbook(io.BytesIO(data), data_only=True)
    segments: List[ExtractedSegment] = []
    for sheet_idx, sheet_name in enumerate(wb.sheetnames, start=1):
        ws = wb[sheet_name]
        rows = list(ws.iter_rows(values_only=True))
        if not rows:
            continue

        # Find first non-empty row with >= 2 populated cells to use as table header if available
        header: Optional[List[str]] = None
        lines: List[str] = [f"Sheet: {sheet_name}"]
        for row in rows:
            vals = [str(v).strip() if v is not None else "" for v in row]
            if not any(vals):
                continue
            non_empty = [v for v in vals if v]
            if header is None and len(non_empty) >= 2:
                header = vals
                lines.append("Columns: " + " | ".join(v for v in vals if v))
                continue
            if header and len(non_empty) >= 2:
                parts = [f"{h}: {v}" for h, v in zip(header, vals) if h and v]
                if not parts:
                    parts = non_empty
                lines.append(" ; ".join(parts))
            else:
                lines.append(" | ".join(non_empty))

        text = clean_text("\n".join(lines))
        if text:
            segments.append(
                ExtractedSegment(text=text, page_number=sheet_idx, section_name=sheet_name)
            )
    return segments


def extract_document(data: bytes, file_type: str) -> List[ExtractedSegment]:
    ft = file_type.lower().lstrip(".")
    if ft == "pdf":
        return extract_pdf(data)
    if ft == "docx":
        return extract_docx(data)
    if ft == "xlsx":
        return extract_xlsx(data)
    if ft in ("txt", "md"):
        text = clean_text(data.decode("utf-8", errors="replace"))
        return [ExtractedSegment(text=text, page_number=1, section_name="Document")] if text else []
    raise ValueError(f"Unsupported file type: {file_type}")
