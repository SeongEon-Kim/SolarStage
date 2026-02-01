from app.services.upstage.document_parse import parse_document
from app.workflows.state import SyllabusState


async def parse_node(state: SyllabusState) -> dict:
    try:
        result = await parse_document(state["file_path"])
        return {
            "parsed_html": result["html"],
            "parsed_markdown": result["markdown"],
            "elements": result["elements"],
        }
    except Exception as e:
        return {"error": f"Parse failed: {e}"}
