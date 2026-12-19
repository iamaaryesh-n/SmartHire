import uuid
from pathlib import Path

from app.core.config import get_settings


def _dir() -> Path:
    p = Path(get_settings().upload_dir)
    p.mkdir(parents=True, exist_ok=True)
    return p


def save_pdf(data: bytes) -> str:
    name = f"{uuid.uuid4().hex}.pdf"
    (_dir() / name).write_bytes(data)
    return name


# Names are always server-generated, so there is no path traversal risk.
def delete_files(names: list[str]) -> None:
    for n in names:
        (_dir() / n).unlink(missing_ok=True)
