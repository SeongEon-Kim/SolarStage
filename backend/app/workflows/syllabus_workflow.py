"""PDF → Parse → Extract → Evidence linking workflow."""
from langgraph.graph import StateGraph, END
from app.workflows.state import SyllabusState
from app.workflows.nodes.parse import parse_node
from app.workflows.nodes.extract import extract_node
from app.workflows.nodes.evidence import evidence_node


def should_continue(state: SyllabusState) -> str:
    if state.get("error"):
        return "end"
    return "continue"


def build_syllabus_graph():
    g = StateGraph(SyllabusState)
    g.add_node("parse", parse_node)
    g.add_node("extract", extract_node)
    g.add_node("evidence", evidence_node)

    g.set_entry_point("parse")
    g.add_conditional_edges("parse", should_continue, {"continue": "extract", "end": END})
    g.add_conditional_edges("extract", should_continue, {"continue": "evidence", "end": END})
    g.add_edge("evidence", END)

    return g.compile()


syllabus_graph = build_syllabus_graph()
