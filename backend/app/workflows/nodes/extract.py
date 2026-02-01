import logging
from app.services.upstage.information_extract import extract_syllabus_from_file, extract_syllabus
from app.workflows.state import SyllabusState

logger = logging.getLogger(__name__)


async def extract_node(state: SyllabusState) -> dict:
    if state.get("error"):
        return {}

    # 1차: Upstage Information Extract API (파일 직접 전달)
    try:
        logger.info("Trying Upstage IE API with file: %s", state["file_path"])
        data = await extract_syllabus_from_file(state["file_path"])
        logger.info("IE API succeeded")
        return {"extract_data": data}
    except Exception as e:
        logger.warning("IE API failed: %s, falling back to Solar LLM", e)

    # 2차 폴백: Solar LLM으로 텍스트 기반 추출
    text = state.get("parsed_markdown") or state.get("parsed_html", "")
    if not text:
        return {"error": "No parsed text available and IE API failed"}
    try:
        data = await extract_syllabus(text)
        logger.info("Solar LLM extract succeeded")
        return {"extract_data": data}
    except Exception as e:
        return {"error": f"Extract failed: {e}"}
