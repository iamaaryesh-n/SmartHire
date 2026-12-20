import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "eval" / "scripts"))
import generate_hard as g  # noqa: E402
import metrics as m  # noqa: E402

from app.services.skills import plain_key  # noqa: E402


def test_overlap_counted_once_and_gap_excluded() -> None:
    assert len(g.month_set([(0, 11), (6, 17)])) == 18
    assert len(g.month_set([(0, 11), (20, 31)])) == 24


def test_date_formats() -> None:
    idx = 2021 * 12 + 2
    assert [g.fmt_date(idx, s) for s in (0, 1, 2)] == ["Mar 2021", "03/2021", "March 2021"]
    assert g.range_text(idx, None, 2) == "March 2021 to Present"


def test_timeline_invariants() -> None:
    rng = random.Random(1)
    for present in (True, False):
        for kind in ("none", "overlap", "gap"):
            newer, older = g.build_timeline(rng, 3, present, kind)[:2]
            end_new = g.REF_IDX if newer[1] is None else newer[1]
            assert (newer[1] is None) == present and end_new <= g.REF_IDX
            assert older[1] is not None and older[0] <= older[1]
            if kind == "none":
                assert older[1] == newer[0] - 1
            if kind == "overlap":
                assert older[1] >= newer[0]
            if kind == "gap":
                assert older[1] < newer[0] - 1


def test_plain_vs_normalized_matching() -> None:
    pred, truth = {"a": ["JS"]}, {"a": ["JavaScript"]}
    assert m.skill_prf(pred, truth)["f1"] == 1.0
    assert m.skill_prf(pred, truth, plain_key)["f1"] == 0.0
