"""Compare two syllabus extracts."""

import json
from langgraph.graph import StateGraph, END
from app.workflows.state import ComparisonState
from app.utils.normalization import normalize_grading_item
from app.services.upstage.solar_llm import chat
from app.services.upstage.groundedness import check_groundedness


def _safe(val, default="-"):
    if val is None:
        return default
    if isinstance(val, list):
        return ", ".join(str(v) for v in val) if val else default
    return str(val) if val else default


async def build_comparison(state: ComparisonState) -> dict:
    a, b = state["extract_a"], state["extract_b"]

    # ── 1. Overview comparison (기본 정보) ──
    overview_rows = []

    # 교수 정보
    instr_a = a.get("instructor") or {}
    instr_b = b.get("instructor") or {}
    overview_rows.append(
        {
            "category": "overview",
            "item": "교수",
            "syllabus_a": _safe(instr_a.get("name")),
            "syllabus_b": _safe(instr_b.get("name")),
        }
    )
    overview_rows.append(
        {
            "category": "overview",
            "item": "이메일",
            "syllabus_a": _safe(instr_a.get("email")),
            "syllabus_b": _safe(instr_b.get("email")),
        }
    )
    overview_rows.append(
        {
            "category": "overview",
            "item": "오피스아워",
            "syllabus_a": _safe(instr_a.get("office_hours")),
            "syllabus_b": _safe(instr_b.get("office_hours")),
        }
    )

    # 강의 개요
    overview_rows.append(
        {
            "category": "overview",
            "item": "강의 개요",
            "syllabus_a": _safe(a.get("course_description")),
            "syllabus_b": _safe(b.get("course_description")),
        }
    )

    # 교재
    def format_textbooks(textbooks):
        if not textbooks:
            return "-"
        parts = []
        for tb in textbooks:
            t = tb.get("title", "")
            author = tb.get("author", "")
            typ = tb.get("type", "")
            line = t
            if author:
                line += f" ({author})"
            if typ:
                line += f" [{typ}]"
            parts.append(line)
        return "\n".join(parts) if parts else "-"

    overview_rows.append(
        {
            "category": "overview",
            "item": "교재",
            "syllabus_a": format_textbooks(a.get("textbooks")),
            "syllabus_b": format_textbooks(b.get("textbooks")),
        }
    )

    # 선수과목
    overview_rows.append(
        {
            "category": "overview",
            "item": "선수과목",
            "syllabus_a": _safe(a.get("prerequisites")),
            "syllabus_b": _safe(b.get("prerequisites")),
        }
    )

    # 수업 시간
    def format_schedule(schedule):
        if not schedule:
            return "-"
        return ", ".join(
            f"{s.get('day', '')} {s.get('start_time', '')}-{s.get('end_time', '')} {s.get('room', '')}".strip()
            for s in schedule
        )

    overview_rows.append(
        {
            "category": "overview",
            "item": "수업 시간",
            "syllabus_a": format_schedule(a.get("schedule")),
            "syllabus_b": format_schedule(b.get("schedule")),
        }
    )

    # 정책
    pol_a = a.get("policies") or {}
    pol_b = b.get("policies") or {}
    overview_rows.append(
        {
            "category": "overview",
            "item": "출석 정책",
            "syllabus_a": _safe(pol_a.get("attendance")),
            "syllabus_b": _safe(pol_b.get("attendance")),
        }
    )
    overview_rows.append(
        {
            "category": "overview",
            "item": "지각/결석 정책",
            "syllabus_a": _safe(pol_a.get("late_policy")),
            "syllabus_b": _safe(pol_b.get("late_policy")),
        }
    )
    overview_rows.append(
        {
            "category": "overview",
            "item": "팀 프로젝트 정책",
            "syllabus_a": _safe(pol_a.get("team_policy")),
            "syllabus_b": _safe(pol_b.get("team_policy")),
        }
    )

    # ── 2. Grading comparison (배점) ──
    grading_rows = []
    a_grading = {normalize_grading_item(g["item"]): g for g in a.get("grading", [])}
    b_grading = {normalize_grading_item(g["item"]): g for g in b.get("grading", [])}
    all_items = sorted(set(list(a_grading.keys()) + list(b_grading.keys())))

    for item in all_items:
        ga = a_grading.get(item, {})
        gb = b_grading.get(item, {})
        grading_rows.append(
            {
                "category": "grading",
                "item": item,
                "syllabus_a": (
                    f"{ga.get('weight_percent')}%"
                    if ga.get("weight_percent") is not None
                    else "-"
                ),
                "syllabus_b": (
                    f"{gb.get('weight_percent')}%"
                    if gb.get("weight_percent") is not None
                    else "-"
                ),
                "evidence_ref_a": ga.get("evidence_ref"),
                "evidence_ref_b": gb.get("evidence_ref"),
            }
        )

    # ── 3. Weekly comparison (주차별) ──
    weekly_rows = []
    a_weeks = {w["week"]: w for w in a.get("weekly_plan", [])}
    b_weeks = {w["week"]: w for w in b.get("weekly_plan", [])}
    all_weeks = sorted(set(list(a_weeks.keys()) + list(b_weeks.keys())))

    for week in all_weeks:
        wa = a_weeks.get(week, {})
        wb = b_weeks.get(week, {})
        topic_a = wa.get("topic", "-")
        topic_b = wb.get("topic", "-")
        deliv_a = wa.get("deliverables", "")
        deliv_b = wb.get("deliverables", "")
        val_a = topic_a + (f" ({deliv_a})" if deliv_a else "")
        val_b = topic_b + (f" ({deliv_b})" if deliv_b else "")
        weekly_rows.append(
            {
                "category": "weekly",
                "item": f"Week {week}",
                "syllabus_a": val_a,
                "syllabus_b": val_b,
                "evidence_ref_a": wa.get("evidence_ref"),
                "evidence_ref_b": wb.get("evidence_ref"),
            }
        )

    context = json.dumps({"a": a, "b": b}, ensure_ascii=False)[:4000]
    return {
        "overview_comparison": overview_rows,
        "grading_comparison": grading_rows,
        "weekly_comparison": weekly_rows,
        "context_text": context,
    }


async def summarize(state: ComparisonState) -> dict:
    a, b = state["extract_a"], state["extract_b"]
    title_a = a.get("course_title", "A")
    title_b = b.get("course_title", "B")
    instr_a = (a.get("instructor") or {}).get("name", "교수A")
    instr_b = (b.get("instructor") or {}).get("name", "교수B")

    prompt = f"""두 강의계획서를 비교 요약해주세요.

**{title_a} ({instr_a})** vs **{title_b} ({instr_b})**

기본정보 비교:
{json.dumps(state.get('overview_comparison', []), ensure_ascii=False)}

배점 비교:
{json.dumps(state['grading_comparison'], ensure_ascii=False)}

주차별 비교 (일부):
{json.dumps(state['weekly_comparison'][:5], ensure_ascii=False)}

중요:
- 요약에서 "강의A", "강의B" 대신 반드시 "{instr_a} 교수님", "{instr_b} 교수님"으로 호칭하세요.
- 교재, 평가방식, 수업 스타일, 정책 등 전반적인 차이를 포함하세요.
- 다루는 주제와 학습 목표의 차이점에 대해서도 언급하세요.
- 한국어로 5~8문장으로 작성하세요.
- 마크다운 문법(**, ##, - 등)은 절대 사용하지 마세요. 순수 텍스트로만 작성하세요.
- 번호 매기기는 "1. 2. 3." 형식으로 하세요."""

    try:
        summary = await chat(
            "당신은 대학 강의계획서 분석 전문가입니다. 근거 기반으로 정확하게 비교 요약하세요.",
            prompt,
        )
        return {"summary": summary}
    except Exception as e:
        return {"summary": f"요약 생성 실패: {e}"}


async def verify_groundedness(state: ComparisonState) -> dict:
    try:
        result = await check_groundedness(
            state.get("context_text", ""), state.get("summary", "")
        )
        return {"grounded": result["grounded"]}
    except Exception:
        return {"grounded": None}


def build_comparison_graph():
    g = StateGraph(ComparisonState)
    g.add_node("compare", build_comparison)
    g.add_node("summarize", summarize)
    g.add_node("groundedness", verify_groundedness)

    g.set_entry_point("compare")
    g.add_edge("compare", "summarize")
    g.add_edge("summarize", "groundedness")
    g.add_edge("groundedness", END)

    return g.compile()


comparison_graph = build_comparison_graph()
