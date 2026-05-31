import re
import csv
from io import BytesIO, StringIO
from pathlib import Path
import fitz

ALLOWED_KNOWLEDGE_EXTENSIONS = {".pdf", ".csv", ".xlsx"}
ALLOWED_KNOWLEDGE_MIME_TYPES = {
    "application/pdf",
    "text/csv",
    "application/csv",
    "application/vnd.ms-excel",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
}


def is_allowed_knowledge_file(filename: str | None, content_type: str | None) -> bool:
    extension = Path(filename or "").suffix.lower()
    return extension in ALLOWED_KNOWLEDGE_EXTENSIONS and (content_type or "") in ALLOWED_KNOWLEDGE_MIME_TYPES


def extract_text_from_pdf(pdf_bytes: bytes) -> str:
    document = fitz.open(stream=pdf_bytes, filetype="pdf")
    text = "\n".join(page.get_text("text") for page in document)
    return clean_text(text)


def extract_text_from_csv(file_bytes: bytes) -> str:
    try:
        decoded = file_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        decoded = file_bytes.decode("latin-1")
    reader = csv.reader(StringIO(decoded))
    rows = [" | ".join(cell.strip() for cell in row if cell.strip()) for row in reader]
    return clean_text(" ".join(row for row in rows if row))


def extract_text_from_xlsx(file_bytes: bytes) -> str:
    from openpyxl import load_workbook

    workbook = load_workbook(BytesIO(file_bytes), read_only=True, data_only=True)
    rows: list[str] = []
    for sheet in workbook.worksheets:
        rows.append(f"Sheet: {sheet.title}")
        for row in sheet.iter_rows(values_only=True):
            values = [str(value).strip() for value in row if value is not None and str(value).strip()]
            if values:
                rows.append(" | ".join(values))
    workbook.close()
    return clean_text(" ".join(rows))


def extract_text_from_knowledge_file(file_bytes: bytes, storage_path: str) -> str:
    extension = Path(storage_path).suffix.lower()
    if extension == ".pdf":
        return extract_text_from_pdf(file_bytes)
    if extension == ".csv":
        return extract_text_from_csv(file_bytes)
    if extension == ".xlsx":
        return extract_text_from_xlsx(file_bytes)
    raise ValueError("Unsupported knowledge file type")


def clean_text(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def chunk_text(text: str, chunk_size: int = 1000, overlap: int = 200) -> list[str]:
    if not text:
        return []
    chunks: list[str] = []
    start = 0
    while start < len(text):
        end = min(start + chunk_size, len(text))
        chunks.append(text[start:end])
        if end == len(text):
            break
        start = max(end - overlap, 0)
    return chunks
