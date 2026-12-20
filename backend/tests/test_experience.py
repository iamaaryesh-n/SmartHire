from datetime import date

import pytest
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.schemas.extraction import ResumeExtraction, Role
from app.services.experience import years_from_roles
from app.services.extraction import extract_resume
from app.services.skills import canonical
from tests.fakes import FakeLLM
from tests.test_extraction_service import _resume

T = date(2026, 1, 31)


def R(a: str, b: str) -> Role:
    return Role(start=a, end=b)


def test_overlap_counted_once() -> None:
    assert years_from_roles([R("2020-01", "2020-12"), R("2020-07", "2021-06")], T) == 1.5


def test_gap_excluded() -> None:
    assert years_from_roles([R("2020-01", "2020-12"), R("2022-01", "2022-12")], T) == 2.0


def test_present_and_future_cap() -> None:
    assert years_from_roles([R("2025-01", "present")], T) == 1.1
    assert years_from_roles([R("2025-06", "2030-01")], T) == 0.7


def test_bad_roles_skipped() -> None:
    assert years_from_roles([R("garbage", "2020-01"), R("2021-05", "2021-01")], T) is None
    assert years_from_roles([R("garbage", "2020-01"), R("2020-01", "2020-12")], T) == 1.0


def test_code_overrides_llm_years(db_session: Session, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(get_settings(), "reference_date", "2026-01-31")
    out = ResumeExtraction(skills=["python"], years_experience=30, education=[], titles=[],
                           roles=[R("2024-01", "2024-12")])
    assert extract_resume(db_session, FakeLLM([out]), _resume(db_session)).years_experience == 1.0


def test_llm_years_kept_when_no_roles(db_session: Session) -> None:
    out = ResumeExtraction(skills=[], years_experience=4, education=[], titles=[])
    assert extract_resume(db_session, FakeLLM([out]), _resume(db_session)).years_experience == 4.0


def test_new_aliases() -> None:
    assert canonical("Apache Spark") == canonical("Spark")
    assert canonical("Torch") == canonical("PyTorch")
    assert canonical("TF") != canonical("TensorFlow")  # ambiguous with Terraform, so not aliased
