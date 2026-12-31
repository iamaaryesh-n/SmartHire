from functools import lru_cache
from typing import Protocol

import numpy as np

from app.core.config import get_settings


class Embedder(Protocol):
    dim: int

    def embed(self, texts: list[str]) -> np.ndarray: ...


class FastEmbedder:
    def __init__(self, name: str) -> None:
        from fastembed import TextEmbedding

        self._model = TextEmbedding(name, threads=1)
        self.dim = int(self.embed(["probe"]).shape[1])

    def embed(self, texts: list[str]) -> np.ndarray:
        vecs = np.asarray(list(self._model.embed(texts, batch_size=8)), dtype=np.float32)
        norms = np.linalg.norm(vecs, axis=1, keepdims=True)
        return vecs / np.clip(norms, 1e-12, None)


@lru_cache
def get_embedder() -> Embedder:
    return FastEmbedder(get_settings().embedding_model)
