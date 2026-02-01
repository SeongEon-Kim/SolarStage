"use client";

import type { UploadResponse, ScheduleSlot } from "@/lib/types";

interface CourseSlot {
  courseTitle: string;
  instructor: string;
  room: string;
  day: string;
  startMin: number; // minutes from 00:00
  endMin: number;
  color: string;
}

interface Props {
  uploads: UploadResponse[];
  selectedIds: Set<string>;
}

const DAYS = ["월", "화", "수", "목", "금"];
const COLORS = [
  "bg-[#ECEFFD] border-accent/30",
  "bg-[#FFF3E0] border-orange-300",
  "bg-[#E8F5E9] border-green-300",
  "bg-[#FCE4EC] border-pink-300",
  "bg-[#E0F7FA] border-cyan-300",
  "bg-[#F3E5F5] border-purple-300",
];

const HOUR_START = 9;
const HOUR_END = 18;
const ROW_HEIGHT = 48; // px per hour

// 교시 → 실제 시작 시각 (분) 매핑 (1교시=09:00, 50분 수업+10분 쉬는시간)
const GYOSI_START: Record<number, number> = {};
for (let i = 1; i <= 15; i++) {
  GYOSI_START[i] = 9 * 60 + (i - 1) * 60; // 1교시=540, 2교시=600, ...
}

function parseTime(t: string | null | undefined): number | null {
  if (!t) return null;
  const clean = t.replace(/\s/g, "");
  // HH:MM format
  const m = clean.match(/(\d{1,2}):(\d{2})/);
  if (m) return parseInt(m[1]) * 60 + parseInt(m[2]);
  // 교시 format (e.g. "7교시")
  const mg = clean.match(/(\d{1,2})교시/);
  if (mg) return GYOSI_START[parseInt(mg[1])] ?? null;
  // bare hour
  const m2 = clean.match(/^(\d{1,2})$/);
  if (m2) return parseInt(m2[1]) * 60;
  return null;
}

function isOfficeHour(s: ScheduleSlot): boolean {
  const fields = [s.room, s.day, s.start_time, s.end_time].map((v) => (v || "").toLowerCase());
  const all = fields.join(" ");
  return (
    all.includes("office hour") ||
    all.includes("office_hour") ||
    all.includes("오피스아워") ||
    all.includes("오피스 아워") ||
    all.includes("상담") ||
    all.includes("면담")
  );
}

function deduplicateSchedule(schedule: ScheduleSlot[]): ScheduleSlot[] {
  const seen = new Set<string>();
  return schedule.filter((s) => {
    const key = `${s.day}|${s.start_time}|${s.end_time}|${s.room}`;
    if (seen.has(key)) return false;
    seen.add(key);
    return true;
  });
}

function normalizeDay(d: string | null | undefined): string | null {
  if (!d) return null;
  const t = d.trim();
  for (const day of DAYS) {
    if (t.includes(day)) return day;
  }
  const map: Record<string, string> = {
    mon: "월", tue: "화", wed: "수", thu: "목", fri: "금",
    monday: "월", tuesday: "화", wednesday: "수", thursday: "목", friday: "금",
  };
  const lower = t.toLowerCase();
  return map[lower] || null;
}

export function detectOverlaps(uploads: UploadResponse[], selectedIds: Set<string>): string[] {
  const slots: { id: string; day: string; start: number; end: number }[] = [];

  for (const u of uploads) {
    if (!selectedIds.has(u.document_id)) continue;
    for (const s of deduplicateSchedule(u.extract?.schedule || [])) {
      if (isOfficeHour(s)) continue;
      const day = normalizeDay(s.day);
      const start = parseTime(s.start_time);
      const end = parseTime(s.end_time);
      if (day && start != null && end != null) {
        slots.push({ id: u.document_id, day, start, end });
      }
    }
  }

  const conflicts: Set<string> = new Set();
  for (let i = 0; i < slots.length; i++) {
    for (let j = i + 1; j < slots.length; j++) {
      if (slots[i].id === slots[j].id) continue;
      if (slots[i].day !== slots[j].day) continue;
      if (slots[i].start < slots[j].end && slots[j].start < slots[i].end) {
        conflicts.add(slots[i].id);
        conflicts.add(slots[j].id);
      }
    }
  }
  return Array.from(conflicts);
}

export default function Timetable({ uploads, selectedIds }: Props) {
  const selectedUploads = uploads.filter((u) => selectedIds.has(u.document_id));
  if (selectedUploads.length === 0) return null;

  // Build slots
  const courseSlots: CourseSlot[] = [];
  const colorMap = new Map<string, string>();
  let colorIdx = 0;

  for (const u of selectedUploads) {
    const ext = u.extract;
    if (!ext?.schedule?.length) continue;

    if (!colorMap.has(u.document_id)) {
      colorMap.set(u.document_id, COLORS[colorIdx % COLORS.length]);
      colorIdx++;
    }
    const color = colorMap.get(u.document_id)!;

    for (const s of deduplicateSchedule(ext.schedule)) {
      if (isOfficeHour(s)) continue;
      const day = normalizeDay(s.day);
      const startMin = parseTime(s.start_time);
      const endMin = parseTime(s.end_time);
      if (!day || startMin == null || endMin == null) continue;

      courseSlots.push({
        courseTitle: ext.course_title || "Unknown",
        instructor: ext.instructor?.name || "",
        room: s.room || "",
        day,
        startMin,
        endMin,
        color,
      });
    }
  }

  // Merge consecutive slots for the same course on the same day
  const mergedSlots: CourseSlot[] = [];
  const grouped = new Map<string, CourseSlot[]>();
  for (const slot of courseSlots) {
    const key = `${slot.courseTitle}__${slot.instructor}__${slot.day}`;
    if (!grouped.has(key)) grouped.set(key, []);
    grouped.get(key)!.push(slot);
  }
  for (const slots of grouped.values()) {
    slots.sort((a, b) => a.startMin - b.startMin);
    let current = { ...slots[0] };
    for (let i = 1; i < slots.length; i++) {
      // If consecutive (end matches next start, or gap <= 10 min)
      if (slots[i].startMin - current.endMin <= 10) {
        current.endMin = Math.max(current.endMin, slots[i].endMin);
        if (!current.room && slots[i].room) current.room = slots[i].room;
      } else {
        mergedSlots.push(current);
        current = { ...slots[i] };
      }
    }
    mergedSlots.push(current);
  }

  const overlaps = detectOverlaps(uploads, selectedIds);
  const totalHeight = (HOUR_END - HOUR_START) * ROW_HEIGHT;

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between">
        <h3 className="font-semibold">시간표 미리보기</h3>
        {overlaps.length > 0 && (
          <span className="text-xs bg-red-100 text-red-600 px-2 py-1 rounded font-medium">
            시간 겹침 발견
          </span>
        )}
      </div>

      <div className="border border-surface-light rounded-lg overflow-hidden">
        <div className="grid grid-cols-[60px_repeat(5,1fr)]">
          {/* Header */}
          <div className="bg-surface-light px-2 py-2 text-xs text-center font-medium border-b border-surface-light" />
          {DAYS.map((d) => (
            <div key={d} className="bg-surface-light px-2 py-2 text-xs text-center font-medium border-b border-l border-surface-light">
              {d}
            </div>
          ))}

          {/* Time grid */}
          <div className="relative" style={{ height: totalHeight }}>
            {Array.from({ length: HOUR_END - HOUR_START }, (_, i) => (
              <div
                key={i}
                className="absolute w-full text-[10px] text-foreground/40 text-right pr-2 border-t border-surface-light"
                style={{ top: i * ROW_HEIGHT, height: ROW_HEIGHT }}
              >
                {HOUR_START + i}:00
              </div>
            ))}
          </div>

          {DAYS.map((day) => {
            const daySlots = mergedSlots.filter((s) => s.day === day);
            return (
              <div key={day} className="relative border-l border-surface-light" style={{ height: totalHeight }}>
                {/* Hour lines */}
                {Array.from({ length: HOUR_END - HOUR_START }, (_, i) => (
                  <div
                    key={i}
                    className="absolute w-full border-t border-surface-light"
                    style={{ top: i * ROW_HEIGHT }}
                  />
                ))}

                {/* Course blocks */}
                {daySlots.map((slot, idx) => {
                  const top = ((slot.startMin - HOUR_START * 60) / 60) * ROW_HEIGHT;
                  const height = ((slot.endMin - slot.startMin) / 60) * ROW_HEIGHT;
                  return (
                    <div
                      key={idx}
                      className={`absolute left-0.5 right-0.5 rounded border ${slot.color} px-1.5 py-1 overflow-hidden`}
                      style={{ top: Math.max(0, top), height: Math.max(20, height) }}
                    >
                      <p className="text-[11px] font-semibold leading-tight truncate">{slot.courseTitle}</p>
                      <p className="text-[9px] text-foreground/50 truncate">
                        {slot.instructor}{slot.room ? ` · ${slot.room}` : ""}
                      </p>
                    </div>
                  );
                })}
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
