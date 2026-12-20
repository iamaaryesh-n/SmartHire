import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "eval" / "scripts"))
import generate_prose as gp  # noqa: E402

SRC = "Engineer, Acme Corp, Mar 2020 - Present\n- Built services using Python, FastAPI and SQL."
TRUTH = ["Python", "FastAPI", "SQL"]
GOOD = "I have worked as an engineer at Acme Corp from Mar 2020 to Present, building services with Python, FastAPI and SQL."


def test_good_rewrite_passes() -> None:
    assert gp.check(SRC, GOOD, TRUTH) is None


def test_changed_date_and_new_year_rejected() -> None:
    assert "date" in (gp.check(SRC, GOOD.replace("Mar 2020", "Apr 2020"), TRUTH) or "")
    assert gp.check(SRC, GOOD + " Studied until 2018.", TRUTH) == "new year appeared"


def test_missing_and_leaked_skills_rejected() -> None:
    assert gp.check(SRC, GOOD.replace(", FastAPI and SQL", " and FastAPI"), TRUTH) == "missing SQL"
    assert gp.check(SRC, GOOD + " I also use Kubernetes.", TRUTH) == "leaked Kubernetes"


def test_sql_not_matched_inside_postgresql() -> None:
    assert gp.check(SRC, GOOD.replace("and SQL", "and PostgreSQL"), TRUTH) == "missing SQL"
