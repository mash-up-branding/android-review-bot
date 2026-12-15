"""토큰 사용량과 추정 비용."""

from __future__ import annotations

from dataclasses import dataclass

from ..config import PRICE_CACHE_READ, PRICE_CACHE_WRITE, PRICE_INPUT, PRICE_OUTPUT


@dataclass
class Usage:
    input: int = 0
    output: int = 0
    cache_read: int = 0
    cache_write: int = 0
    turns: int = 0

    def add(self, usage) -> None:
        self.turns += 1
        self.input += usage.input_tokens
        self.output += usage.output_tokens
        self.cache_read += usage.cache_read_input_tokens or 0
        self.cache_write += usage.cache_creation_input_tokens or 0

    @property
    def cost(self) -> float:
        return (self.input * PRICE_INPUT + self.output * PRICE_OUTPUT
                + self.cache_read * PRICE_CACHE_READ + self.cache_write * PRICE_CACHE_WRITE) / 1_000_000

    def __str__(self) -> str:
        return (f"turns={self.turns} input={self.input} output={self.output} "
                f"cache_read={self.cache_read} cache_write={self.cache_write} cost≈${self.cost:.3f}")
