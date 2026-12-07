import re

TOKEN_PATTERN = re.compile(r"\w+|[^\w\s]", flags=re.UNICODE)


def token_spans(text: str) -> list[tuple[int, int]]:
    """Return approximate token offsets: Unicode word runs and punctuation marks."""
    return [(match.start(), match.end()) for match in TOKEN_PATTERN.finditer(text)]


def count_tokens(text: str) -> int:
    return len(token_spans(text))
