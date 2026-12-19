"""Resume text extraction service (pdfplumber primary, pypdf fallback, TXT/MD)."""

from __future__ import annotations

import io
import re
from dataclasses import dataclass
from pathlib import Path

from app.core.config import settings

ALLOWED_EXTENSIONS = frozenset({".pdf", ".txt", ".md"})
ALLOWED_MIME_TYPES = frozenset(
    {
        "application/pdf",
        "application/x-pdf",
        "text/plain",
        "text/markdown",
        "text/x-markdown",
        "application/octet-stream",  # fallback sent by some browsers/CLI clients
    }
)


class ResumeExtractionError(Exception):
    """Base error raised when a resume file cannot be validated or extracted."""


class UnsupportedFileTypeError(ResumeExtractionError):
    """Raised when the uploaded file extension or MIME type is unsupported."""


class FileTooLargeError(ResumeExtractionError):
    """Raised when the uploaded file exceeds the configured size limit."""


class EmptyResumeTextError(ResumeExtractionError):
    """Raised when no readable text can be extracted from a file."""


@dataclass(frozen=True, slots=True)
class ExtractedResume:
    """Normalized text and metadata returned by the resume extractor."""

    text: str
    file_name: str
    parser: str
    page_count: int


def normalize_text(text: str) -> str:
    """Clean extracted text while preserving readable line breaks."""
    cleaned = text.replace("\x00", "").replace("\r\n", "\n").replace("\r", "\n")
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in cleaned.split("\n")]
    normalized = "\n".join(lines)
    normalized = re.sub(r"\n{3,}", "\n\n", normalized)
    return normalized.strip()


def _validate_file(
    content: bytes,
    file_name: str,
    content_type: str | None = None,
    max_bytes: int | None = None,
) -> tuple[str, str]:
    safe_name = Path(file_name or "").name.strip()
    if not safe_name:
        raise UnsupportedFileTypeError("A valid filename with extension (.pdf, .txt, .md) is required.")

    ext = Path(safe_name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        allowed = ", ".join(sorted(ALLOWED_EXTENSIONS))
        raise UnsupportedFileTypeError(
            f"Unsupported file extension '{ext or '(none)'}'. Allowed: {allowed}."
        )

    if content_type:
        mime = content_type.split(";", 1)[0].strip().lower()
        if mime and mime not in ALLOWED_MIME_TYPES:
            raise UnsupportedFileTypeError(
                f"Unsupported MIME type '{mime}' for file '{safe_name}'."
            )

    if not content:
        raise EmptyResumeTextError(f"Uploaded file '{safe_name}' is empty.")

    limit = settings.max_upload_bytes if max_bytes is None else max_bytes
    if len(content) > limit:
        limit_mb = limit / (1024 * 1024)
        raise FileTooLargeError(
            f"File '{safe_name}' ({len(content)} bytes) exceeds limit of {limit_mb:.1f} MB."
        )

    return safe_name, ext


def _extract_pdf_with_pdfplumber(content: bytes) -> tuple[str, int]:
    import pdfplumber

    pages: list[str] = []
    with pdfplumber.open(io.BytesIO(content)) as pdf:
        page_count = len(pdf.pages)
        for page in pdf.pages:
            page_text = page.extract_text() or ""
            if page_text.strip():
                pages.append(page_text)
    return "\n\n".join(pages), page_count


def _extract_pdf_with_pypdf(content: bytes) -> tuple[str, int]:
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(content))
    page_count = len(reader.pages)
    pages: list[str] = []
    for page in reader.pages:
        page_text = page.extract_text() or ""
        if page_text.strip():
            pages.append(page_text)
    return "\n\n".join(pages), page_count


def _extract_pdf(content: bytes, file_name: str) -> ExtractedResume:
    if b"%PDF" not in content[:1024]:
        raise ResumeExtractionError(f"File '{file_name}' does not appear to be a valid PDF.")

    errors: list[str] = []

    try:
        raw_text, page_count = _extract_pdf_with_pdfplumber(content)
        normalized = normalize_text(raw_text)
        if normalized:
            return ExtractedResume(
                text=normalized,
                file_name=file_name,
                parser="pdfplumber",
                page_count=page_count,
            )
    except Exception as exc:  # pragma: no cover - exercised via fallback tests
        errors.append(f"pdfplumber: {exc}")

    try:
        raw_text, page_count = _extract_pdf_with_pypdf(content)
        normalized = normalize_text(raw_text)
        if normalized:
            return ExtractedResume(
                text=normalized,
                file_name=file_name,
                parser="pypdf",
                page_count=page_count,
            )
    except Exception as exc:  # pragma: no cover - exercised via fallback tests
        errors.append(f"pypdf: {exc}")

    if errors:
        detail = "; ".join(errors)
        raise ResumeExtractionError(f"Failed to parse PDF '{file_name}' ({detail}).")

    raise EmptyResumeTextError(
        f"No selectable text found in '{file_name}'. Scanned/image-only PDFs are not supported yet."
    )


def _decode_plain_text(content: bytes) -> str:
    for encoding in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            return content.decode(encoding)
        except UnicodeDecodeError:
            continue
    return content.decode("utf-8", errors="replace")


def extract_resume_text(
    content: bytes,
    file_name: str,
    *,
    content_type: str | None = None,
    max_bytes: int | None = None,
) -> ExtractedResume:
    """Validate and extract clean text from a PDF, TXT, or Markdown resume file."""
    safe_name, ext = _validate_file(
        content=content,
        file_name=file_name,
        content_type=content_type,
        max_bytes=max_bytes,
    )

    if ext == ".pdf":
        return _extract_pdf(content, safe_name)

    normalized = normalize_text(_decode_plain_text(content))
    if not normalized:
        raise EmptyResumeTextError(f"File '{safe_name}' contains no readable text.")

    return ExtractedResume(
        text=normalized,
        file_name=safe_name,
        parser="text",
        page_count=1,
    )
