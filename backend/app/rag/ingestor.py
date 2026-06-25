"""
Phoenix AI — Document Ingestor
Extracts clean text (with page metadata) from PDF, DOCX, MD, and TXT files.
Returns a list of (text, page_num) tuples ready for chunking.
"""
from __future__ import annotations

from pathlib import Path
from typing import NamedTuple

from app.utils import logger


class PageText(NamedTuple):
    text: str
    page_num: int   # 1-indexed; 1 for non-paged formats


class IngestError(Exception):
    pass


async def ingest_file(file_path: str | Path) -> list[PageText]:
    """
    Extract text from any supported file type.
    Returns list of PageText — one item per page (PDF) or one item total (others).
    Raises IngestError on failure.
    """
    path = Path(file_path)
    if not path.exists():
        raise IngestError(f"File not found: {file_path}")

    ext = path.suffix.lower()
    logger.info(f"Ingesting [{ext}] file: {path.name}")

    if ext == ".pdf":
        return _ingest_pdf(path)
    elif ext in (".md", ".txt", ".rst", ".log", ".csv"):
        return _ingest_text(path)
    elif ext in (".docx", ".doc"):
        return _ingest_docx(path)
    elif ext == ".html":
        return _ingest_html(path)
    else:
        raise IngestError(f"Unsupported file type: {ext}")


def _ingest_pdf(path: Path) -> list[PageText]:
    """Extract text page by page using PyMuPDF."""
    try:
        import fitz  # PyMuPDF
        doc = fitz.open(str(path))
        pages: list[PageText] = []
        for page_num in range(len(doc)):
            page = doc[page_num]
            text = page.get_text("text")
            if text and text.strip():
                pages.append(PageText(text=text, page_num=page_num + 1))
        doc.close()
        if not pages:
            raise IngestError("PDF appears to be empty or image-only (no extractable text)")
        logger.info(f"PDF extracted: {len(pages)} pages with text")
        return pages
    except ImportError:
        raise IngestError("PyMuPDF not installed. Run: pip install PyMuPDF")
    except Exception as e:
        raise IngestError(f"PDF extraction failed: {e}")


def _ingest_text(path: Path) -> list[PageText]:
    """Read plain text / markdown as a single page."""
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
        if not text.strip():
            raise IngestError("File is empty")
        return [PageText(text=text, page_num=1)]
    except IngestError:
        raise
    except Exception as e:
        raise IngestError(f"Text extraction failed: {e}")


def _ingest_docx(path: Path) -> list[PageText]:
    """Extract text from Word document using python-docx."""
    try:
        from docx import Document
        doc = Document(str(path))
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
        # Also extract table text
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    if cell.text.strip():
                        paragraphs.append(cell.text)
        text = "\n\n".join(paragraphs)
        if not text.strip():
            raise IngestError("DOCX appears to be empty")
        return [PageText(text=text, page_num=1)]
    except ImportError:
        raise IngestError("python-docx not installed. Run: pip install python-docx")
    except IngestError:
        raise
    except Exception as e:
        raise IngestError(f"DOCX extraction failed: {e}")


def _ingest_html(path: Path) -> list[PageText]:
    """Strip HTML tags and extract readable text."""
    try:
        from html.parser import HTMLParser

        class _Extractor(HTMLParser):
            def __init__(self):
                super().__init__()
                self.parts: list[str] = []
                self._skip = False

            def handle_starttag(self, tag, attrs):
                if tag in ("script", "style", "nav", "footer"):
                    self._skip = True
                if tag in ("p", "div", "h1", "h2", "h3", "h4", "li", "br", "tr"):
                    self.parts.append("\n")

            def handle_endtag(self, tag):
                if tag in ("script", "style", "nav", "footer"):
                    self._skip = False

            def handle_data(self, data):
                if not self._skip and data.strip():
                    self.parts.append(data.strip())

        html = path.read_text(encoding="utf-8", errors="replace")
        p = _Extractor()
        p.feed(html)
        text = " ".join(p.parts)
        return [PageText(text=text, page_num=1)]
    except Exception as e:
        raise IngestError(f"HTML extraction failed: {e}")


def supported_extensions() -> set[str]:
    return {".pdf", ".md", ".txt", ".rst", ".docx", ".doc", ".html", ".log", ".csv"}
