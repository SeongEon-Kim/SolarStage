from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import get_db
from app.models import SyllabusExtract
from app.schemas import ComparisonResult
from app.workflows.comparison_workflow import comparison_graph

router = APIRouter()


class CompareRequest(BaseModel):
    document_id_a: str
    document_id_b: str


@router.post("/api/compare", response_model=ComparisonResult)
async def compare_syllabi(req: CompareRequest, db: AsyncSession = Depends(get_db)):
    ext_a = await db.execute(select(SyllabusExtract).where(SyllabusExtract.document_id == req.document_id_a))
    ext_b = await db.execute(select(SyllabusExtract).where(SyllabusExtract.document_id == req.document_id_b))
    a = ext_a.scalar_one_or_none()
    b = ext_b.scalar_one_or_none()

    if not a or not b:
        raise HTTPException(status_code=404, detail="One or both syllabus extracts not found")

    result = await comparison_graph.ainvoke({
        "extract_a": a.data,
        "extract_b": b.data,
        "document_id_a": req.document_id_a,
        "document_id_b": req.document_id_b,
    })

    # Build labels from extract data
    data_a, data_b = a.data, b.data
    instr_a = (data_a.get("instructor") or {}).get("name", "")
    instr_b = (data_b.get("instructor") or {}).get("name", "")
    title_a = data_a.get("course_title", "")
    title_b = data_b.get("course_title", "")
    label_a = f"{title_a} ({instr_a})" if instr_a else title_a or "강의 A"
    label_b = f"{title_b} ({instr_b})" if instr_b else title_b or "강의 B"

    return ComparisonResult(
        label_a=label_a,
        label_b=label_b,
        overview_comparison=result.get("overview_comparison", []),
        grading_comparison=result.get("grading_comparison", []),
        weekly_comparison=result.get("weekly_comparison", []),
        summary=result.get("summary", ""),
        grounded=result.get("grounded"),
    )
