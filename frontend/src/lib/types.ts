export interface GradingItem {
  item: string;
  weight_percent?: number | null;
  note?: string | null;
  evidence_ref?: string | null;
}

export interface WeeklyPlanItem {
  week: number;
  topic?: string | null;
  deliverables?: string | null;
  due_dates?: string | null;
  evidence_ref?: string | null;
}

export interface AssessmentItem {
  title?: string | null;
  type?: string | null;
  date?: string | null;
  due_date?: string | null;
  weight_percent?: number | null;
  evidence_ref?: string | null;
}

export interface SyllabusExtract {
  course_title?: string | null;
  course_code?: string | null;
  semester?: string | null;
  instructor?: { name?: string; email?: string; office_hours?: string } | null;
  grading: GradingItem[];
  weekly_plan: WeeklyPlanItem[];
  assessments_assignments: AssessmentItem[];
  assessments_exams: AssessmentItem[];
  assessments_presentations: AssessmentItem[];
  policies?: { late_policy?: string; attendance?: string; team_policy?: string } | null;
  prerequisites: string[];
  schedule: ScheduleSlot[];
}

export interface ScheduleSlot {
  day?: string | null;
  start_time?: string | null;
  end_time?: string | null;
  room?: string | null;
}

export interface UploadResponse {
  session_id: string;
  document_id: string;
  extract?: SyllabusExtract | null;
}

export interface ComparisonRow {
  category: string;
  item: string;
  syllabus_a?: string | null;
  syllabus_b?: string | null;
  evidence_ref_a?: string | null;
  evidence_ref_b?: string | null;
}

export interface ComparisonResult {
  label_a: string;
  label_b: string;
  overview_comparison: ComparisonRow[];
  grading_comparison: ComparisonRow[];
  weekly_comparison: ComparisonRow[];
  summary: string;
  grounded?: boolean | null;
}

export interface DeadlineEvent {
  week: number;
  course_title: string;
  event_type: string;
  title: string;
  weight: number;
  evidence_ref?: string | null;
}

export interface WeeklyLoad {
  week: number;
  score: number;
  events: DeadlineEvent[];
}

export interface DeadlineResult {
  weekly_loads: WeeklyLoad[];
  peak_weeks: number[];
  summary: string;
  grounded?: boolean | null;
}

export interface ChatMessage {
  role: "user" | "assistant" | "tool";
  content: string;
  toolName?: string;
}

export interface EvidenceEntry {
  evidence_ref: string;
  document_id: string;
  document_name?: string | null;
  field?: string | null;
  page?: number | null;
  quote?: string | null;
  bbox?: Record<string, number> | null;
}
