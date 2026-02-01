from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from app.database import get_db
from app.models import EvidenceIndex, Document
from app.schemas import EvidenceEntry

router = APIRouter()


@router.get("/api/evidence/{evidence_ref}", response_model=EvidenceEntry)
async def get_evidence(evidence_ref: str, db: AsyncSession = Depends(get_db)):
    row = await db.execute(
        select(EvidenceIndex)
        .where(EvidenceIndex.evidence_ref == evidence_ref)
        .options(selectinload(EvidenceIndex.document))
    )
    ev = row.scalar_one_or_none()
    if not ev:
        raise HTTPException(status_code=404, detail="Evidence not found")

    doc_name = ev.document.filename if ev.document else None

    return EvidenceEntry(
        evidence_ref=ev.evidence_ref,
        document_id=ev.document_id,
        document_name=doc_name,
        field=ev.field,
        page=ev.page,
        quote=ev.quote,
        bbox=ev.bbox,
    )
