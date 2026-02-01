from app.utils.evidence import build_evidence_entries
from app.workflows.state import SyllabusState


async def evidence_node(state: SyllabusState) -> dict:
    if state.get("error") or not state.get("extract_data"):
        return {}
    data, evidence_list = build_evidence_entries(
        state["extract_data"],
        state["document_id"],
        state.get("elements", []),
        state.get("parsed_markdown", ""),
    )
    return {"extract_data": data, "evidence_list": evidence_list}
