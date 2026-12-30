import os

import numpy as np
import pytest

from app.services import ranking


def test_numpy_fallback_matches_faiss(monkeypatch: pytest.MonkeyPatch) -> None:
    if ranking.faiss is None:
        pytest.skip("faiss is not importable in this environment")
    rng = np.random.default_rng(0)
    v = rng.normal(size=(6, 8)).astype("float32")
    v /= np.linalg.norm(v, axis=1, keepdims=True)
    q = rng.normal(size=(1, 8)).astype("float32")
    q /= np.linalg.norm(q)
    with_faiss = ranking._similarities(v, q, 8)
    monkeypatch.setattr(ranking, "faiss", None)
    without = ranking._similarities(v, q, 8)
    assert with_faiss.keys() == without.keys()
    assert all(abs(with_faiss[k] - without[k]) < 1e-5 for k in with_faiss)


def test_faiss_active_when_required() -> None:
    if os.environ.get("REQUIRE_FAISS") == "1":
        assert ranking.faiss is not None, "numpy fallback in use; FAISS failed to import"
