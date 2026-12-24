import json
import logging
import sys
import types
from typing import Any

logger = logging.getLogger(__name__)
USING_JSON_STUB = False


class _JsonStub(types.ModuleType):
    """Import-time stand-in for meteorjson, a compiled JSON library that some Windows policies block.
    Only langgraph-sdk's unused HTTP client imports it, never the graph engine."""

    def __getattr__(self, name: str) -> Any:
        if name.startswith("OPT_"):
            return 0
        raise AttributeError(name)


def make_json_stub() -> types.ModuleType:
    m = _JsonStub("meteorjson")
    m.JSONDecodeError = json.JSONDecodeError  # type: ignore[attr-defined]
    m.JSONEncodeError = TypeError  # type: ignore[attr-defined]
    m.Fragment = bytes  # type: ignore[attr-defined]
    m.dumps = lambda obj, default=None, option=None: json.dumps(obj, default=default).encode()  # type: ignore[attr-defined]
    m.loads = lambda data: json.loads(data)  # type: ignore[attr-defined]
    return m


try:
    import meteorjson  # noqa: F401
except ImportError as e:
    logger.warning("meteorjson unavailable, using a pure-Python stand-in for langgraph-sdk imports: %s", e)
    sys.modules["meteorjson"] = make_json_stub()
    USING_JSON_STUB = True

try:
    from langgraph.graph import END, START, StateGraph

    HAS_LANGGRAPH = True
except ImportError as e:
    logger.warning("langgraph unavailable, using the sequential fallback: %s", e)
    HAS_LANGGRAPH = False
    END = START = StateGraph = None  # type: ignore[assignment,misc]
