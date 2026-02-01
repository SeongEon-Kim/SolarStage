"""Agent tools for the ReAct chat agent."""

import json
from langchain_core.tools import tool
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.database import async_session
from app.models import Document, SyllabusExtract, EvidenceIndex
from app.workflows.comparison_workflow import comparison_graph
from app.workflows.deadline_workflow import deadline_graph


async def fetch_documents_for_session(session_id: str) -> list[dict]:
    """Fetch document list for a session (called directly, not as a tool)."""
    async with async_session() as db:
        rows = await db.execute(
            select(Document)
            .where(Document.session_id == session_id)
            .options(selectinload(Document.extract))
        )
        docs = rows.scalars().all()
        result = []
        for doc in docs:
            title = None
            if doc.extract and doc.extract.data:
                title = doc.extract.data.get("course_title")
            result.append({
                "document_id": doc.id,
                "filename": doc.filename,
                "course_title": title,
            })
        return result


@tool
async def compare_syllabi(document_id_a: str, document_id_b: str) -> str:
    """두 강의계획서를 비교합니다. 두 문서의 document_id를 받아 비교 결과(개요, 성적, 주간 비교표 및 요약)를 반환합니다."""
    async with async_session() as db:
        ext_a = (await db.execute(
            select(SyllabusExtract).where(SyllabusExtract.document_id == document_id_a)
        )).scalar_one_or_none()
        ext_b = (await db.execute(
            select(SyllabusExtract).where(SyllabusExtract.document_id == document_id_b)
        )).scalar_one_or_none()

        if not ext_a or not ext_b:
            return json.dumps({"error": "하나 이상의 문서를 찾을 수 없습니다."}, ensure_ascii=False)

        result = await comparison_graph.ainvoke({
            "extract_a": ext_a.data,
            "extract_b": ext_b.data,
            "document_id_a": document_id_a,
            "document_id_b": document_id_b,
        })

        data_a, data_b = ext_a.data, ext_b.data
        instr_a = (data_a.get("instructor") or {}).get("name", "")
        instr_b = (data_b.get("instructor") or {}).get("name", "")
        title_a = data_a.get("course_title", "")
        title_b = data_b.get("course_title", "")
        label_a = f"{title_a} ({instr_a})" if instr_a else title_a or "강의 A"
        label_b = f"{title_b} ({instr_b})" if instr_b else title_b or "강의 B"

        return json.dumps({
            "label_a": label_a,
            "label_b": label_b,
            "overview_comparison": result.get("overview_comparison", []),
            "grading_comparison": result.get("grading_comparison", []),
            "weekly_comparison": result.get("weekly_comparison", []),
            "summary": result.get("summary", ""),
            "grounded": result.get("grounded"),
        }, ensure_ascii=False)


@tool
async def analyze_deadlines(document_ids: list[str]) -> str:
    """여러 강의계획서의 마감 일정을 분석합니다. document_id 목록을 받아 주간 부하와 피크 주간을 반환합니다."""
    async with async_session() as db:
        extracts = []
        doc_ids = []
        for did in document_ids:
            row = await db.execute(
                select(SyllabusExtract).where(SyllabusExtract.document_id == did)
            )
            ext = row.scalar_one_or_none()
            if ext:
                extracts.append(ext.data)
                doc_ids.append(did)

        if not extracts:
            return json.dumps({"error": "문서를 찾을 수 없습니다."}, ensure_ascii=False)

        result = await deadline_graph.ainvoke({
            "extracts": extracts,
            "document_ids": doc_ids,
        })

        return json.dumps({
            "weekly_loads": result.get("weekly_loads", []),
            "peak_weeks": result.get("peak_weeks", []),
            "summary": result.get("summary", ""),
            "grounded": result.get("grounded"),
        }, ensure_ascii=False)


@tool
async def get_evidence(evidence_ref: str) -> str:
    """근거 자료를 조회합니다. evidence_ref를 받아 해당 근거의 출처, 인용문 등을 반환합니다."""
    async with async_session() as db:
        row = await db.execute(
            select(EvidenceIndex)
            .where(EvidenceIndex.evidence_ref == evidence_ref)
            .options(selectinload(EvidenceIndex.document))
        )
        ev = row.scalar_one_or_none()
        if not ev:
            return json.dumps({"error": "근거를 찾을 수 없습니다."}, ensure_ascii=False)

        return json.dumps({
            "evidence_ref": ev.evidence_ref,
            "document_id": ev.document_id,
            "document_name": ev.document.filename if ev.document else None,
            "field": ev.field,
            "page": ev.page,
            "quote": ev.quote,
            "bbox": ev.bbox,
        }, ensure_ascii=False)
