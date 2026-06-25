"""
Phoenix AI — Text Chunker
Recursive character splitter that respects paragraph and sentence
boundaries. Returns overlapping chunks with position metadata.
"""
from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass
class Chunk:
    """A single text chunk with full positional metadata."""
    text: str
    index: int          # chunk index within document
    char_start: int     # character offset in original document
    char_end: int
    page_num: int | None = None   # set for PDF chunks
    token_estimate: int = 0       # rough token count (chars / 4)

    def to_metadata(self) -> dict:
        return {
            "chunk_index": self.index,
            "char_start": self.char_start,
            "char_end": self.char_end,
            "page_num": self.page_num if self.page_num is not None else -1,
            "token_estimate": self.token_estimate,
        }


class RecursiveChunker:
    """
    Splits text by trying progressively finer separators:
    paragraphs → sentences → words → characters.
    Always produces chunks within [min_size, max_size] with overlap.
    """

    # Separator hierarchy: try each in order
    SEPARATORS = [
        "\n\n\n",   # section breaks
        "\n\n",     # paragraphs
        "\n",       # lines
        ". ",       # sentences
        "! ",
        "? ",
        "; ",
        ", ",
        " ",        # words
        "",         # characters (last resort)
    ]

    def __init__(
        self,
        chunk_size: int = 512,
        chunk_overlap: int = 64,
        min_chunk_size: int = 50,
    ):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.min_chunk_size = min_chunk_size

    def split(self, text: str, page_num: int | None = None) -> list[Chunk]:
        """Split text into chunks and return list of Chunk objects."""
        # Normalise whitespace but preserve paragraph structure
        text = re.sub(r"\r\n", "\n", text)
        text = re.sub(r"\r", "\n", text)
        text = re.sub(r"[ \t]+", " ", text)    # collapse horizontal whitespace
        text = re.sub(r"\n{3,}", "\n\n", text)  # max two blank lines
        text = text.strip()

        if not text:
            return []

        raw_chunks = self._split_recursive(text, self.SEPARATORS)
        merged = self._merge_with_overlap(raw_chunks)

        chunks: list[Chunk] = []
        cursor = 0
        for i, chunk_text in enumerate(merged):
            # Find real start position (handles whitespace gaps)
            start = text.find(chunk_text.strip(), cursor)
            if start == -1:
                start = cursor
            end = start + len(chunk_text)
            cursor = max(cursor, end - self.chunk_overlap)

            chunks.append(Chunk(
                text=chunk_text.strip(),
                index=i,
                char_start=start,
                char_end=end,
                page_num=page_num,
                token_estimate=len(chunk_text) // 4,
            ))

        return [c for c in chunks if len(c.text) >= self.min_chunk_size]

    def _split_recursive(self, text: str, separators: list[str]) -> list[str]:
        """Recursively split text using the best separator."""
        if len(text) <= self.chunk_size:
            return [text]

        # Find which separator exists in text
        sep = ""
        new_seps = []
        for i, s in enumerate(separators):
            if s == "" or s in text:
                sep = s
                new_seps = separators[i + 1:]
                break

        parts = text.split(sep) if sep else [text[i:i+self.chunk_size] for i in range(0, len(text), self.chunk_size)]

        result: list[str] = []
        current = ""
        for part in parts:
            piece = (current + sep + part).strip() if current else part.strip()
            if len(piece) <= self.chunk_size:
                current = piece
            else:
                if current:
                    result.append(current)
                # Part itself too big — recurse
                if len(part) > self.chunk_size:
                    result.extend(self._split_recursive(part, new_seps))
                    current = ""
                else:
                    current = part

        if current:
            result.append(current)

        return result

    def _merge_with_overlap(self, chunks: list[str]) -> list[str]:
        """
        Merge tiny chunks up to chunk_size, then add overlap
        by prepending the tail of the previous chunk.
        """
        if not chunks:
            return []

        merged: list[str] = []
        current = ""

        for chunk in chunks:
            candidate = (current + " " + chunk).strip() if current else chunk.strip()
            if len(candidate) <= self.chunk_size:
                current = candidate
            else:
                if current:
                    merged.append(current)
                # Create overlap: grab last `chunk_overlap` chars of current
                overlap = current[-self.chunk_overlap:] if current else ""
                # Find a clean word boundary in overlap
                if overlap and " " in overlap:
                    overlap = overlap[overlap.index(" ") + 1:]
                current = (overlap + " " + chunk).strip() if overlap else chunk.strip()

        if current:
            merged.append(current)

        return merged
