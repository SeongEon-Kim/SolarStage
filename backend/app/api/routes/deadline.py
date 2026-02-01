from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import get_db
from app.models import SyllabusExtract
from app.schemas import DeadlineResult
from app.workflows.deadline_workflow import deadline_graph

router = APIRouter()


class DeadlineRequest(BaseModel):
    document_ids: list[str]


@router.post("/api/deadline", response_model=DeadlineResult)
async def analyze_deadlines(req: DeadlineRequest, db: AsyncSession = Depends(get_db)):
    if len(req.document_ids) < 1:
        raise HTTPException(status_code=400, detail="At least one document ID required")

    extracts = []
    doc_ids = []
    for did in req.document_ids:
        row = await db.execute(select(SyllabusExtract).where(SyllabusExtract.document_id == did))
        ext = row.scalar_one_or_none()
        if ext:
            extracts.append(ext.data)
            doc_ids.append(did)

    if not extracts:
        raise HTTPException(status_code=404, detail="No syllabus extracts found")

    result = await deadline_graph.ainvoke({
        "extracts": extracts,
        "document_ids": doc_ids,
    })

    return DeadlineResult(
        weekly_loads=result.get("weekly_loads", []),
        peak_weeks=result.get("peak_weeks", []),
        summary=result.get("summary", ""),
        grounded=result.get("grounded"),
    )
