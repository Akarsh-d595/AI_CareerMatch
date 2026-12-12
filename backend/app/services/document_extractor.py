from dataclasses import dataclass
import hashlib
import io
from pathlib import Path
import re
import uuid
import zipfile

import docx
import fitz  # PyMuPDF
from PIL import Image, ImageOps
import pytesseract

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger("document_extractor")

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".png", ".jpg", ".jpeg"}


class DocumentValidationError(ValueError):
    """Raised when an uploaded file fails extension, size, or magic-byte checks."""


class EmptyDocumentError(ValueError):
    """Raised when an uploaded document contains no readable text."""


class CorruptedDocumentError(ValueError):
    """Raised when an uploaded file cannot be opened or decoded."""


@dataclass
class ExtractedDocument:
    original_filename: str
    stored_filename: str
    file_path: str
    file_type: str
    file_size_bytes: int
    file_hash: str
    extraction_method: str
    text: str


def _configure_tesseract() -> None:
    settings = get_settings()
    if settings.TESSERACT_CMD:
        pytesseract.pytesseract.tesseract_cmd = settings.TESSERACT_CMD


def validate_upload_bytes(filename: str, content: bytes) -> tuple[str, str]:
    """Validate file extension, size, non-emptiness, and magic header."""
    settings = get_settings()
    if not filename:
        raise DocumentValidationError("Filename is missing.")

    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise DocumentValidationError(
            f"Unsupported file type '{ext}'. Allowed types: PDF, DOCX, PNG, JPG, JPEG."
        )

    if not content:
        raise EmptyDocumentError("Uploaded file is empty (0 bytes).")

    if len(content) > settings.max_resume_bytes:
        raise DocumentValidationError(
            f"File size exceeds the maximum allowed limit of {settings.MAX_RESUME_SIZE_MB} MB."
        )

    # Magic byte / signature checks
    if ext == ".pdf" and not content.lstrip().startswith(b"%PDF"):
        raise CorruptedDocumentError("File does not have a valid PDF signature.")
    if ext == ".png" and not content.startswith(b"\x89PNG\r\n\x1a\n"):
        raise CorruptedDocumentError("File does not have a valid PNG signature.")
    if ext in {".jpg", ".jpeg"} and not content.startswith(b"\xff\xd8\xff"):
        raise CorruptedDocumentError("File does not have a valid JPEG signature.")
    if ext == ".docx":
        try:
            with zipfile.ZipFile(io.BytesIO(content)) as zf:
                if "word/document.xml" not in zf.namelist():
                    raise CorruptedDocumentError("DOCX archive is missing word/document.xml.")
        except zipfile.BadZipFile as exc:
            raise CorruptedDocumentError("File is not a valid DOCX archive.") from exc

    return ext.lstrip("."), hashlib.sha256(content).hexdigest()


def save_uploaded_file(filename: str, content: bytes) -> tuple[str, str, str, int, str]:
    """Validate and securely store uploaded file with an opaque UUID filename."""
    file_type, file_hash = validate_upload_bytes(filename, content)
    settings = get_settings()
    safe_ext = Path(filename).suffix.lower()
    stored_filename = f"{uuid.uuid4().hex}{safe_ext}"
    dest = settings.upload_path / stored_filename
    dest.write_bytes(content)
    return stored_filename, str(dest), file_type, len(content), file_hash


def _ocr_pil_image(img: Image.Image) -> str:
    """Preprocess image and run Tesseract OCR."""
    _configure_tesseract()
    gray = ImageOps.grayscale(img)
    gray = ImageOps.autocontrast(gray)
    try:
        return pytesseract.image_to_string(gray)
    except pytesseract.TesseractNotFoundError as exc:
        raise CorruptedDocumentError(
            "Tesseract OCR binary is not installed or not found on PATH. "
            "Install Tesseract OCR or configure TESSERACT_CMD to process scanned PDFs and images."
        ) from exc
    except Exception as exc:
        raise CorruptedDocumentError(f"OCR processing failed: {exc}") from exc


def extract_text_from_pdf_bytes(content: bytes) -> tuple[str, str]:
    """Extract text from digital PDF using PyMuPDF, falling back to OCR for scanned pages."""
    try:
        doc = fitz.open(stream=content, filetype="pdf")
    except Exception as exc:
        raise CorruptedDocumentError(f"Unable to open PDF document: {exc}") from exc

    try:
        if doc.page_count == 0:
            raise EmptyDocumentError("PDF contains zero pages.")

        pages_text: list[str] = []
        for page in doc:
            pages_text.append(page.get_text("text") or "")

        combined = "\n".join(pages_text).strip()
        alnum_count = len(re.findall(r"[A-Za-z0-9]", combined))

        # If meaningful digital text exists, return it directly
        if alnum_count >= 40:
            return combined, "pymupdf"

        # Otherwise treat as scanned PDF and run OCR across pages (cap at 10 pages for laptop safety)
        ocr_chunks: list[str] = []
        for idx, page in enumerate(doc):
            if idx >= 10:
                break
            pix = page.get_pixmap(dpi=220)
            img = Image.open(io.BytesIO(pix.tobytes("png")))
            ocr_text = _ocr_pil_image(img)
            if ocr_text.strip():
                ocr_chunks.append(ocr_text.strip())

        ocr_combined = "\n".join(ocr_chunks).strip()
        if len(re.findall(r"[A-Za-z0-9]", ocr_combined)) < 10:
            raise EmptyDocumentError("Scanned PDF did not yield readable text via OCR.")
        return ocr_combined, "tesseract_ocr"
    finally:
        doc.close()


def extract_text_from_docx_bytes(content: bytes) -> tuple[str, str]:
    """Extract paragraphs and table text from DOCX using python-docx."""
    try:
        document = docx.Document(io.BytesIO(content))
    except Exception as exc:
        raise CorruptedDocumentError(f"Unable to parse DOCX document: {exc}") from exc

    lines: list[str] = []
    for para in document.paragraphs:
        txt = para.text.strip()
        if txt:
            lines.append(txt)

    for table in document.tables:
        for row in table.rows:
            row_cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if row_cells:
                lines.append(" | ".join(row_cells))

    combined = "\n".join(lines).strip()
    if len(re.findall(r"[A-Za-z0-9]", combined)) < 10:
        raise EmptyDocumentError("DOCX document does not contain readable text.")
    return combined, "python-docx"


def extract_text_from_image_bytes(content: bytes) -> tuple[str, str]:
    """Extract text from PNG/JPG/JPEG image using Pillow + Tesseract OCR."""
    try:
        img = Image.open(io.BytesIO(content))
        img.verify()
        img = Image.open(io.BytesIO(content))
    except Exception as exc:
        raise CorruptedDocumentError(f"Invalid or corrupted image file: {exc}") from exc

    text = _ocr_pil_image(img).strip()
    if len(re.findall(r"[A-Za-z0-9]", text)) < 10:
        raise EmptyDocumentError("Image did not yield readable text via OCR.")
    return text, "tesseract_ocr"


def extract_text_from_file(file_path: str, file_type: str) -> tuple[str, str]:
    """Extract text from a previously saved file path."""
    path = Path(file_path)
    if not path.exists():
        raise CorruptedDocumentError("Stored resume file could not be located.")
    content = path.read_bytes()
    ft = file_type.lower().lstrip(".")
    if ft == "pdf":
        return extract_text_from_pdf_bytes(content)
    if ft == "docx":
        return extract_text_from_docx_bytes(content)
    if ft in {"png", "jpg", "jpeg"}:
        return extract_text_from_image_bytes(content)
    raise DocumentValidationError(f"Unsupported file type: {file_type}")


def process_upload_and_extract(filename: str, content: bytes) -> ExtractedDocument:
    """Validate, preserve original file safely, and extract readable resume text."""
    stored_filename, file_path, file_type, file_size, file_hash = save_uploaded_file(
        filename, content
    )
    try:
        text, method = extract_text_from_file(file_path, file_type)
    except Exception:
        # Remove unusable/empty file from disk if extraction fails on upload
        Path(file_path).unlink(missing_ok=True)
        raise

    logger.info("Extracted %s bytes of text via %s", len(text), method)
    return ExtractedDocument(
        original_filename=filename,
        stored_filename=stored_filename,
        file_path=file_path,
        file_type=file_type,
        file_size_bytes=file_size,
        file_hash=file_hash,
        extraction_method=method,
        text=text,
    )
