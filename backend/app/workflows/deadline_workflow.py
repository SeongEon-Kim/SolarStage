"""Deadline Peak analysis: N syllabi → weekly load → peak weeks."""
import json
from collections import defaultdict
from langgraph.graph import StateGraph, END
from app.workflows.state import DeadlineState
from app.utils.normalization import normalize_event_type
from app.services.upstage.solar_llm import chat
from app.services.upstage.groundedness import check_groundedness

EVENT_WEIGHTS = {
    "assignment": 2,
    "quiz": 2,
    "exam": 5,
    "project": 4,
    "presentation": 3,
}


def _parse_week_from_date(date_str: str | None, weekly_plan: list[dict]) -> int | None:
    """Try to figure out which week an event falls in."""
    if not date_str:
        return None
    date_lower = date_str.strip().lower()
    # Try direct week reference like "8주", "week 8"
    import re
    m = re.search(r"(\d+)\s*주|week\s*(\d+)", date_lower)
    if m:
        return int(m.group(1) or m.group(2))
    return None


async def extract_events(state: DeadlineState) -> dict:
    events = []
    for ext_data in state["extracts"]:
        course = ext_data.get("course_title", "Unknown")
        assessments = ext_data.get("assessments", {})
        weekly_plan = ext_data.get("weekly_plan", [])

        # From assessments
        for a in assessments.get("assignments", []):
            week = _parse_week_from_date(a.get("due_date"), weekly_plan)
            etype = normalize_event_type(a.get("type", "assignment"))
            base = EVENT_WEIGHTS.get(etype, 2)
            wp = a.get("weight_percent") or 0
            score = base * (1 + wp / 100)
            if week:
                events.append({
                    "week": week, "course_title": course, "event_type": etype,
                    "title": a.get("title", "과제"), "weight": round(score, 2),
                    "evidence_ref": a.get("evidence_ref"),
                })

        for e in assessments.get("exams", []):
            etype = "exam"
            week = _parse_week_from_date(e.get("date"), weekly_plan)
            # Default weeks for midterm/final
            if not week:
                if "mid" in (e.get("type") or "").lower():
                    week = 8
                elif "final" in (e.get("type") or "").lower():
                    week = 16
            base = EVENT_WEIGHTS["exam"]
            wp = e.get("weight_percent") or 0
            score = base * (1 + wp / 100)
            if week:
                events.append({
                    "week": week, "course_title": course, "event_type": etype,
                    "title": e.get("type", "시험"), "weight": round(score, 2),
                    "evidence_ref": e.get("evidence_ref"),
                })

        for p in assessments.get("presentations", []):
            week = _parse_week_from_date(p.get("date"), weekly_plan)
            base = EVENT_WEIGHTS["presentation"]
            if week:
                events.append({
                    "week": week, "course_title": course, "event_type": "presentation",
                    "title": p.get("topic", "발표"), "weight": base,
                    "evidence_ref": p.get("evidence_ref"),
                })

        # From weekly_plan deliverables
        for w in weekly_plan:
            if w.get("deliverables"):
                events.append({
                    "week": w["week"], "course_title": course, "event_type": "assignment",
                    "title": w["deliverables"], "weight": 2.0,
                    "evidence_ref": w.get("evidence_ref"),
                })

    return {"events": events}


async def compute_loads(state: DeadlineState) -> dict:
    by_week = defaultdict(lambda: {"score": 0.0, "events": []})
    for ev in state.get("events", []):
        w = ev["week"]
        by_week[w]["score"] += ev["weight"]
        by_week[w]["events"].append(ev)

    weekly_loads = [
        {"week": w, "score": round(d["score"], 2), "events": d["events"]}
        for w, d in sorted(by_week.items())
    ]

    scores = [(wl["week"], wl["score"]) for wl in weekly_loads]
    scores.sort(key=lambda x: -x[1])
    peak_weeks = [s[0] for s in scores[:3]]

    context = json.dumps(weekly_loads, ensure_ascii=False)[:3000]
    return {"weekly_loads": weekly_loads, "peak_weeks": peak_weeks, "context_text": context}


async def summarize_deadline(state: DeadlineState) -> dict:
    peaks = state.get("peak_weeks", [])
    loads = state.get("weekly_loads", [])
    prompt = f"""다음 주차별 학업 부하 데이터를 분석하여 요약해주세요.

피크 주간: {peaks}
주차별 부하:
{json.dumps(loads[:10], ensure_ascii=False)}

한국어로 3~5문장으로 피크 주간 분석과 학기 부하 분포를 요약하세요.
구체적인 이벤트명과 주차를 언급하세요."""

    try:
        summary = await chat(
            "당신은 대학생의 학기 일정 분석 전문가입니다.",
            prompt,
        )
        return {"summary": summary}
    except Exception as e:
        return {"summary": f"요약 생성 실패: {e}"}


async def verify_groundedness(state: DeadlineState) -> dict:
    try:
        result = await check_groundedness(state.get("context_text", ""), state.get("summary", ""))
        return {"grounded": result["grounded"]}
    except Exception:
        return {"grounded": None}


def build_deadline_graph():
    g = StateGraph(DeadlineState)
    g.add_node("extract_events", extract_events)
    g.add_node("compute_loads", compute_loads)
    g.add_node("summarize", summarize_deadline)
    g.add_node("groundedness", verify_groundedness)

    g.set_entry_point("extract_events")
    g.add_edge("extract_events", "compute_loads")
    g.add_edge("compute_loads", "summarize")
    g.add_edge("summarize", "groundedness")
    g.add_edge("groundedness", END)

    return g.compile()


deadline_graph = build_deadline_graph()
