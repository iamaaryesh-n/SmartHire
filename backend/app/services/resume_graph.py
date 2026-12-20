import re
from typing import Any, Callable, TypedDict

from app.schemas.extraction import ResumeExtraction
from app.services import lg
from app.services.extraction import extract_from_text
from app.services.llm import LLMProvider
from app.services.skills import surface_forms

MAX_ATTEMPTS = 2


class ResumeState(TypedDict, total=False):
    text: str
    result: ResumeExtraction
    unsupported: list[str]
    attempts: int


Nodes = dict[str, Callable[[ResumeState], Any]]


def supported(skill: str, text: str) -> bool:
    return any(
        re.search(r"(?<![A-Za-z0-9])" + re.escape(f) + r"(?![A-Za-z0-9])", text, re.I)
        for f in surface_forms(skill)
    )


def _nodes(llm: LLMProvider) -> Nodes:
    def extract(state: ResumeState) -> dict[str, Any]:
        n = state.get("attempts", 0)
        return {"result": extract_from_text(llm, state["text"], retry=n > 0), "attempts": n + 1}

    def verify(state: ResumeState) -> dict[str, Any]:
        return {"unsupported": [s for s in state["result"].skills if not supported(s, state["text"])]}

    def finalize(state: ResumeState) -> dict[str, Any]:
        bad = set(state.get("unsupported", []))
        r = state["result"]
        return {"result": r.model_copy(update={"skills": [s for s in r.skills if s not in bad]})}

    def route(state: ResumeState) -> str:
        return "extract" if state["unsupported"] and state["attempts"] < MAX_ATTEMPTS else "finalize"

    return {"extract": extract, "verify": verify, "finalize": finalize, "route": route}


def build_graph(llm: LLMProvider) -> Any:
    n = _nodes(llm)
    g = lg.StateGraph(ResumeState)
    for name in ("extract", "verify", "finalize"):
        g.add_node(name, n[name])
    g.add_edge(lg.START, "extract")
    g.add_edge("extract", "verify")
    g.add_conditional_edges("verify", n["route"], {"extract": "extract", "finalize": "finalize"})
    g.add_edge("finalize", lg.END)
    return g.compile()


def run_resume_graph(llm: LLMProvider, text: str) -> ResumeExtraction:
    state: ResumeState = {"text": text, "attempts": 0}
    if lg.HAS_LANGGRAPH:
        return build_graph(llm).invoke(state)["result"]
    n = _nodes(llm)
    while True:
        state.update(n["extract"](state))
        state.update(n["verify"](state))
        if n["route"](state) == "finalize":
            break
    state.update(n["finalize"](state))
    return state["result"]
