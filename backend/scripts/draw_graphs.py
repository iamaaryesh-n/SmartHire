from pathlib import Path

from app.services import lg
from app.services.resume_graph import build_graph as resume_graph
from app.services.workflows import build_graph as rank_graph

if not lg.HAS_LANGGRAPH:
    raise SystemExit("langgraph is not importable in this environment")
parts = {
    "Resume extraction graph": resume_graph(None).get_graph().draw_mermaid(),  # type: ignore[arg-type]
    "Job ranking graph": rank_graph(None, None, None, None).get_graph().draw_mermaid(),  # type: ignore[arg-type]
}
out = Path(__file__).resolve().parents[2] / "docs" / "graphs.md"
out.parent.mkdir(exist_ok=True)
out.write_text("\n\n".join(f"## {k}\n\n```mermaid\n{v}\n```" for k, v in parts.items()) + "\n", encoding="utf-8")
print("Wrote", out)
