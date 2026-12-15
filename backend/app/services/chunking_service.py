from dataclasses import dataclass
from typing import List, Optional

from app.services.extraction_service import ExtractedSegment


@dataclass
class TextChunk:
    chunk_index: int
    content: str
    page_number: Optional[int]
    section_name: Optional[str]


def chunk_segments(
    segments: List[ExtractedSegment],
    *,
    chunk_size: int = 900,
    chunk_overlap: int = 150,
) -> List[TextChunk]:
    chunks: List[TextChunk] = []
    idx = 0

    for seg in segments:
        text = seg.text.strip()
        if not text:
            continue
        if len(text) <= chunk_size:
            chunks.append(
                TextChunk(
                    chunk_index=idx,
                    content=text,
                    page_number=seg.page_number,
                    section_name=seg.section_name,
                )
            )
            idx += 1
            continue

        start = 0
        while start < len(text):
            end = min(start + chunk_size, len(text))
            if end < len(text):
                # Prefer breaking at newline or sentence boundary
                newline_pos = text.rfind("\n", start + chunk_size // 2, end)
                period_pos = text.rfind(". ", start + chunk_size // 2, end)
                split_at = max(newline_pos, period_pos + 1 if period_pos != -1 else -1)
                if split_at > start + 100:
                    end = split_at
            piece = text[start:end].strip()
            if piece:
                chunks.append(
                    TextChunk(
                        chunk_index=idx,
                        content=piece,
                        page_number=seg.page_number,
                        section_name=seg.section_name,
                    )
                )
                idx += 1
            if end >= len(text):
                break
            start = max(end - chunk_overlap, start + 1)

    return chunks
