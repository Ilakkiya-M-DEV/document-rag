from dataclasses import dataclass


@dataclass(frozen=True)
class ChunkingConfig:
    chunk_size_tokens: int = 500
    chunk_overlap_tokens: int = 100

    def __post_init__(self) -> None:
        if self.chunk_size_tokens <= 0:
            raise ValueError("Chunk size must be positive.")
        if self.chunk_overlap_tokens < 0:
            raise ValueError("Chunk overlap cannot be negative.")
        if self.chunk_overlap_tokens >= self.chunk_size_tokens:
            raise ValueError("Chunk overlap must be smaller than chunk size.")
