import os
import shutil
import logging
from fastapi import APIRouter, UploadFile, File, Form, Depends

logger = logging.getLogger(__name__)
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.config import UPLOAD_DIR
from app.models import Session, Document, SyllabusExtract, EvidenceIndex
from app.schemas import UploadResponse
from app.workflows.syllabus_workflow import syllabus_graph

router = APIRouter()


@router.post("/api/upload/syllabus", response_model=UploadResponse)
async def upload_syllabus(
    file: UploadFile = File(...),
    session_id: str | None = Form(None),
    db: AsyncSession = Depends(get_db),
):
    # Create or reuse session
    logger.info("Upload request: session_id=%s, filename=%s", session_id, file.filename)
    if not session_id:
        session = Session()
        db.add(session)
        await db.flush()
        session_id = session.id
    else:
        session = await db.get(Session, session_id)
        if not session:
            session = Session(id=session_id)
            db.add(session)
            await db.flush()

    # Save file
    doc = Document(session_id=session_id, filename=file.filename or "unknown.pdf", file_path="")
    db.add(doc)
    await db.flush()

    file_path = os.path.join(UPLOAD_DIR, f"{doc.id}.pdf")
    with open(file_path, "wb") as f:
        shutil.copyfileobj(file.file, f)
    doc.file_path = file_path
    await db.flush()

    # Run syllabus workflow
    result = await syllabus_graph.ainvoke({
        "file_path": file_path,
        "document_id": doc.id,
    })

    if result.get("error"):
        logger.error("Workflow error: %s", result["error"])
        await db.commit()
        return UploadResponse(session_id=session_id, document_id=doc.id, extract=None)

    # Save parsed content
    doc.parsed_html = result.get("parsed_html")
    doc.parsed_markdown = result.get("parsed_markdown")

    # Save extract
    extract_data = result.get("extract_data", {})
    syllabus_ext = SyllabusExtract(document_id=doc.id, data=extract_data)
    db.add(syllabus_ext)

    # Save evidence
    for ev in result.get("evidence_list", []):
        db.add(EvidenceIndex(
            evidence_ref=ev["evidence_ref"],
            document_id=ev["document_id"],
            page=ev.get("page"),
            quote=ev.get("quote"),
            field=ev.get("field"),
        ))

    await db.commit()

    return UploadResponse(session_id=session_id, document_id=doc.id, extract=_to_schema(extract_data))


def _to_schema(data: dict):
    from app.schemas import SyllabusExtractSchema
    assessments = data.get("assessments", {})
    return SyllabusExtractSchema(
        course_title=data.get("course_title"),
        course_code=data.get("course_code"),
        semester=data.get("semester"),
        course_description=data.get("course_description"),
        instructor=data.get("instructor"),
        grading=data.get("grading", []),
        weekly_plan=data.get("weekly_plan", []),
        assessments_assignments=assessments.get("assignments", []),
        assessments_exams=assessments.get("exams", []),
        assessments_presentations=assessments.get("presentations", []),
        textbooks=data.get("textbooks", []),
        policies=data.get("policies"),
        prerequisites=data.get("prerequisites", []),
        schedule=data.get("schedule", []),
    )
