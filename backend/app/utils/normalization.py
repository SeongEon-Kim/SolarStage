"""Normalize Korean grading/assessment terms to canonical English keys."""

GRADING_MAP = {
    "출석": "attendance",
    "참여": "participation",
    "참여도": "participation",
    "태도": "participation",
    "과제": "assignment",
    "레포트": "assignment",
    "리포트": "assignment",
    "보고서": "assignment",
    "퀴즈": "quiz",
    "중간고사": "midterm",
    "중간시험": "midterm",
    "기말고사": "final",
    "기말시험": "final",
    "프로젝트": "project",
    "팀플": "project",
    "텀프로젝트": "project",
    "팀프로젝트": "project",
    "발표": "presentation",
    "기타": "other",
}

EVENT_TYPE_MAP = {
    "assignment": "assignment",
    "quiz": "quiz",
    "midterm": "exam",
    "final": "exam",
    "exam": "exam",
    "project": "project",
    "presentation": "presentation",
}


def normalize_grading_item(item: str) -> str:
    item_lower = item.strip().lower()
    for k, v in GRADING_MAP.items():
        if k in item_lower:
            return v
    return item_lower


def normalize_event_type(t: str) -> str:
    t_lower = t.strip().lower()
    return EVENT_TYPE_MAP.get(t_lower, t_lower)
