try:
    from langgraph.graph import END, START, StateGraph

    HAS_LANGGRAPH = True
except ImportError:  # e.g. a compiled dependency blocked by an Application Control policy
    HAS_LANGGRAPH = False
    END = START = StateGraph = None  # type: ignore[assignment,misc]
