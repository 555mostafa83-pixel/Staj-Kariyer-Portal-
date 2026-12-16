from io import BytesIO
from pathlib import Path
from zipfile import BadZipFile, ZipFile


MAX_BYTES = 5 * 1024 * 1024
CONTENT_TYPES = {
    ".pdf": "application/pdf",
    ".doc": "application/msword",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}


def read_cv(upload):
    if not upload or not 0 < upload.size <= MAX_BYTES:
        return None
    suffix = Path(upload.name).suffix.lower()
    data = upload.read(MAX_BYTES + 1)
    if len(data) != upload.size:
        return None
    if suffix == ".pdf" and data.startswith(b"%PDF-") and b"%%EOF" in data[-1024:]:
        return data
    if suffix == ".doc" and data.startswith(bytes.fromhex("D0CF11E0A1B11AE1")):
        return data
    if suffix == ".docx" and data.startswith(b"PK"):
        try:
            with ZipFile(BytesIO(data)) as archive:
                if {"[Content_Types].xml", "word/document.xml"}.issubset(archive.namelist()):
                    return data
        except (BadZipFile, UnicodeError, ValueError):
            return None
    return None
