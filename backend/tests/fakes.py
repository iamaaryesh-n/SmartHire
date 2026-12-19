import zlib
from typing import TypeVar

import numpy as np
from pydantic import BaseModel

from app.services.llm import LLMError

T = TypeVar("T", bound=BaseModel)


class FakeLLM:
    def __init__(self, outcomes: list[BaseModel | LLMError]) -> None:
        self.outcomes = list(outcomes)
        self.calls = 0
        self.last_input = ""
        self.last_system = ""

    def extract(self, schema: type[T], system_prompt: str, untrusted_input: str) -> T:
        self.calls += 1
        self.last_input = untrusted_input
        self.last_system = system_prompt
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, LLMError):
            raise outcome
        assert isinstance(outcome, schema)
        return outcome


class FakeEmbedder:
    dim = 64

    def __init__(self) -> None:
        self.calls = 0

    def embed(self, texts: list[str]) -> np.ndarray:
        self.calls += 1
        out = np.zeros((len(texts), self.dim), dtype=np.float32)
        for i, t in enumerate(texts):
            for w in t.lower().replace(",", " ").replace(".", " ").split():
                out[i, zlib.crc32(w.encode()) % self.dim] += 1.0
            n = np.linalg.norm(out[i])
            if n:
                out[i] /= n
        return out
