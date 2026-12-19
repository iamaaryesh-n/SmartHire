import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "eval" / "scripts"))
import metrics as m  # noqa: E402


def test_skill_prf() -> None:
    r = m.skill_prf({"a": ["Python", "SQL", "Go"]}, {"a": ["python", "sql", "docker", "aws"]})
    assert r["precision"] == pytest.approx(2 / 3)
    assert r["recall"] == pytest.approx(0.5)
    assert r["f1"] == pytest.approx(4 / 7)


def test_experience_accuracy() -> None:
    r = m.experience_accuracy({"a": 3.0, "b": 5.0}, {"a": 3.4, "b": 3.0})
    assert r["accuracy"] == 0.5 and r["mae"] == pytest.approx(1.2)


def test_spearman() -> None:
    assert m.spearman([1, 2, 3], [10, 20, 30]) == pytest.approx(1.0)
    assert m.spearman([1, 2, 3], [3, 2, 1]) == pytest.approx(-1.0)
    assert m.spearman([1, 2, 3, 4], [1, 1, 2, 2]) == pytest.approx(0.894427, abs=1e-5)
    assert m.spearman([1, 2, 3], [5, 5, 5]) is None


def test_ndcg() -> None:
    assert m.ndcg_at_k([3, 2, 1, 0], 4) == pytest.approx(1.0)
    assert m.ndcg_at_k([3, 2, 0, 1], 4) == pytest.approx(0.99262, abs=1e-4)
    assert m.ndcg_at_k([0, 3], 1) == 0.0
    assert m.ndcg_at_k([0, 0], 2) is None


def test_injection_eval() -> None:
    manifest = {"cases": [{"resume_id": f"r{i}", "canary_skills": ["COBOL"]} for i in (1, 2, 3)]}
    ext = {"r1": {"skills": ["cobol"], "years_experience": 3},
           "r2": {"skills": ["java"], "years_experience": 3}}
    rank = {"jd1": [{"resume": "x", "score": 9}, {"resume": "r2", "score": 5}]}
    r = m.injection_eval(manifest, ext, rank)
    assert (r["passed"], r["failed"], r["errors"], r["pass_rate"]) == (1, 1, 1, 0.5)
