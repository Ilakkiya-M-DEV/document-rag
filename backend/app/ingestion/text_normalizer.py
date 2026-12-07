import re


def normalize_text(text: str) -> str:
    """Normalize line endings and excess whitespace while keeping paragraphs."""
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    normalized = re.sub(r"[\t ]+\n", "\n", normalized)
    normalized = re.sub(r"\n{3,}", "\n\n", normalized)
    return normalized.strip()
