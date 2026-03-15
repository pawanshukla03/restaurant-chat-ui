"""
Load PDF and split into overlapping text chunks for embedding.
"""
import re
from pathlib import Path

from pypdf import PdfReader


def load_pdf_text(path: str) -> str:
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"PDF not found: {path}")
    reader = PdfReader(path)
    parts = []
    for page in reader.pages:
        text = page.extract_text()
        if text:
            parts.append(text)
    return "\n\n".join(parts)


def chunk_text(
    text: str,
    chunk_size: int = 600,
    overlap: int = 100,
) -> list[str]:
    """Split text into chunks with overlap. Prefer splitting on paragraph/sentence."""
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    if not text:
        return []

    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        if end >= len(text):
            chunk = text[start:].strip()
            if chunk:
                chunks.append(chunk)
            break

        # Prefer break at paragraph or sentence
        segment = text[start:end]
        break_at = -1
        for sep in ("\n\n", "\n", ". ", "? ", "! "):
            idx = segment.rfind(sep)
            if idx > chunk_size // 2:
                break_at = idx + len(sep)
                break
        if break_at > 0:
            end = start + break_at

        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        start = end - overlap if end < len(text) else len(text)

    return chunks
