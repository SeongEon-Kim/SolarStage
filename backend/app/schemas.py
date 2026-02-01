from pydantic import BaseModel


class GradingItem(BaseModel):
    item: str
    weight_percent: float | None = None
    note: str | None = None
    evidence_ref: str | None = None


class WeeklyPlanItem(BaseModel):
    week: int
    topic: str | None = None
    deliverables: str | None = None
    due_dates: str | None = None
    evidence_ref: str | None = None


class AssessmentItem(BaseModel):
    title: str | None = None
    type: str | None = None
    date: str | None = None
    due_date: str | None = None
    weight_percent: float | None = None
    evidence_ref: str | None = None


class Instructor(BaseModel):
    name: str | None = None
    email: str | None = None
    office_hours: str | None = None


class Policies(BaseModel):
    late_policy: str | None = None
    attendance: str | None = None
    team_policy: str | None = None


class ScheduleSlot(BaseModel):
    day: str | None = None
    start_time: str | None = None
    end_time: str | None = None
    room: str | None = None


class Textbook(BaseModel):
    title: str | None = None
    author: str | None = None
    type: str | None = None


class SyllabusExtractSchema(BaseModel):
    course_title: str | None = None
    course_code: str | None = None
    semester: str | None = None
    course_description: str | None = None
    instructor: Instructor | None = None
    grading: list[GradingItem] = []
    weekly_plan: list[WeeklyPlanItem] = []
    assessments_assignments: list[AssessmentItem] = []
    assessments_exams: list[AssessmentItem] = []
    assessments_presentations: list[AssessmentItem] = []
    textbooks: list[Textbook] = []
    policies: Policies | None = None
    prerequisites: list[str] = []
    schedule: list[ScheduleSlot] = []


class EvidenceEntry(BaseModel):
    evidence_ref: str
    document_id: str
    document_name: str | None = None
    field: str | None = None
    page: int | None = None
    quote: str | None = None
    bbox: dict | None = None


class ComparisonRow(BaseModel):
    category: str
    item: str
    syllabus_a: str | None = None
    syllabus_b: str | None = None
    evidence_ref_a: str | None = None
    evidence_ref_b: str | None = None


class ComparisonResult(BaseModel):
    label_a: str = "교수 A"
    label_b: str = "교수 B"
    overview_comparison: list[ComparisonRow] = []
    grading_comparison: list[ComparisonRow] = []
    weekly_comparison: list[ComparisonRow] = []
    summary: str = ""
    grounded: bool | None = None


class DeadlineEvent(BaseModel):
    week: int
    course_title: str
    event_type: str
    title: str
    weight: float
    evidence_ref: str | None = None


class WeeklyLoad(BaseModel):
    week: int
    score: float
    events: list[DeadlineEvent]


class DeadlineResult(BaseModel):
    weekly_loads: list[WeeklyLoad]
    peak_weeks: list[int]
    summary: str
    grounded: bool | None = None


class UploadResponse(BaseModel):
    session_id: str
    document_id: str
    extract: SyllabusExtractSchema | None = None
