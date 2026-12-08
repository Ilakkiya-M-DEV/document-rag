import pytest

from app.chunking.config import ChunkingConfig
from app.chunking.recursive_splitter import split_text
from app.chunking.tokenizer import count_tokens, token_spans


def test_short_text_stays_one_chunk():
    chunks = split_text("A short passage.", ChunkingConfig(10, 2))
    assert len(chunks) == 1
    assert chunks[0].text == "A short passage."
    assert chunks[0].token_count == count_tokens(chunks[0].text)


def test_default_chunk_configuration_is_compatible_safety_margin():
    config = ChunkingConfig()
    assert config.chunk_size_tokens == 200
    assert config.chunk_overlap_tokens == 40


def test_empty_and_whitespace_text_produce_no_chunks():
    assert split_text("", ChunkingConfig()) == []
    assert split_text(" \n\t ", ChunkingConfig()) == []


def test_prefers_paragraph_boundary_when_within_token_limit():
    text = "One two three.\n\nFour five six."
    chunks = split_text(text, ChunkingConfig(5, 1))
    assert chunks[0].text.strip() == "One two three."


def test_prefers_sentence_boundary_when_no_paragraph_fits():
    chunks = split_text("First sentence. Second sentence. Third sentence.", ChunkingConfig(5, 1))
    assert chunks[0].text.strip() == "First sentence."


def test_long_sentence_falls_back_to_token_boundary_and_caps_count():
    chunks = split_text("one two three four five six seven", ChunkingConfig(3, 1))
    assert all(chunk.token_count <= 3 for chunk in chunks)
    assert len(chunks) > 1


def test_overlap_repeats_configured_tokens_without_losing_source_tokens():
    source = "alpha beta gamma delta epsilon zeta eta theta"
    chunks = split_text(source, ChunkingConfig(4, 2))
    tokenized_chunks = [
        [chunk.text[start:end] for start, end in token_spans(chunk.text)]
        for chunk in chunks
    ]
    assert all(len(right) >= 2 and left[-2:] == right[:2]
               for left, right in zip(tokenized_chunks, tokenized_chunks[1:]))

    reconstructed = tokenized_chunks[0][:]
    for chunk_tokens in tokenized_chunks[1:]:
        reconstructed.extend(chunk_tokens[2:])
    assert reconstructed == [source[start:end] for start, end in token_spans(source)]


@pytest.mark.parametrize(
    "size,overlap",
    [(0, 0), (-1, 0), (5, -1), (5, 5), (3, 4)],
)
def test_invalid_chunk_configuration_is_rejected(size: int, overlap: int):
    with pytest.raises(ValueError):
        ChunkingConfig(size, overlap)


def test_unicode_and_punctuation_have_deterministic_approximate_token_counts():
    text = "café 東京!"
    chunks = split_text(text, ChunkingConfig(10, 1))
    assert chunks == split_text(text, ChunkingConfig(10, 1))
    assert chunks[0].token_count == 3
