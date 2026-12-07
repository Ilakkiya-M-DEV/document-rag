from dataclasses import dataclass

from app.chunking.config import ChunkingConfig
from app.chunking.tokenizer import token_spans


@dataclass(frozen=True)
class TextSegment:
    text: str
    token_count: int
    start_offset: int
    end_offset: int


def split_text(text: str, config: ChunkingConfig) -> list[TextSegment]:
    """Split by preferred paragraph, sentence, then token boundaries with overlap."""
    spans = token_spans(text)
    if not spans:
        return []

    segments: list[TextSegment] = []
    start = 0
    while start < len(spans):
        hard_end = min(start + config.chunk_size_tokens, len(spans))
        if hard_end == len(spans):
            end = hard_end
        else:
            end = _preferred_boundary(
                text, spans, start, hard_end, config.chunk_overlap_tokens
            )

        first_offset = spans[start][0]
        last_offset = spans[end - 1][1]
        text_start = 0 if start == 0 else first_offset
        text_end = spans[end][0] if end < len(spans) else len(text)
        segments.append(
            TextSegment(
                text=text[text_start:text_end],
                token_count=end - start,
                start_offset=first_offset,
                end_offset=last_offset,
            )
        )
        if end == len(spans):
            break
        start = max(start + 1, end - config.chunk_overlap_tokens)

    return segments


def _preferred_boundary(
    text: str,
    spans: list[tuple[int, int]],
    start: int,
    hard_end: int,
    overlap_tokens: int,
) -> int:
    paragraph_end = sentence_end = None
    for token_end in range(start + 1, hard_end + 1):
        if token_end - start <= overlap_tokens:
            continue
        current_end = spans[token_end - 1][1]
        next_start = spans[token_end][0] if token_end < len(spans) else len(text)
        separator = text[current_end:next_start]
        if "\n" in separator and separator.count("\n") >= 2:
            paragraph_end = token_end
        if spans[token_end - 1][1] > spans[token_end - 1][0]:
            last_token = text[spans[token_end - 1][0]:current_end]
            if last_token in {".", "!", "?"}:
                sentence_end = token_end

    return paragraph_end or sentence_end or hard_end
