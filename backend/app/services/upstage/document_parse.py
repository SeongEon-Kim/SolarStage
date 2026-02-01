import os
import logging
import httpx
from app.config import UPSTAGE_API_KEY, UPSTAGE_DOCAI_BASE_URL

logger = logging.getLogger(__name__)


async def parse_document(file_path: str, ocr: str = "auto") -> dict:
    """Call Upstage Document Parse API. Returns {"html": ..., "markdown": ...}."""
    url = f"{UPSTAGE_DOCAI_BASE_URL}/document-parse"
    headers = {"Authorization": f"Bearer {UPSTAGE_API_KEY}"}

    file_name = os.path.basename(file_path)
    # Read file content before async context to avoid blocking inside event loop
    with open(file_path, "rb") as f:
        file_bytes = f.read()

    async with httpx.AsyncClient(timeout=120.0) as client:
        resp = await client.post(
            url,
            headers=headers,
            files={"document": (file_name, file_bytes, "application/pdf")},
            data={"ocr": ocr, "output_formats": '["html", "markdown"]'},
        )
        logger.info("Document Parse status=%s", resp.status_code)
        resp.raise_for_status()
        body = resp.json()

    logger.info("Document Parse response keys: %s", list(body.keys()))
    content = body.get("content", {})
    if isinstance(content, str):
        # API may return content as a string directly
        return {"html": content, "markdown": content, "elements": body.get("elements", [])}
    return {
        "html": content.get("html", ""),
        "markdown": content.get("markdown", ""),
        "elements": body.get("elements", []),
    }
