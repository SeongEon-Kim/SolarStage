"use client";

import { useState, useMemo, useRef, useCallback } from "react";
import { useRouter } from "next/navigation";
import FileUpload from "@/components/upload/FileUpload";
import Timetable, { detectOverlaps } from "@/components/timetable/Timetable";
import ChatPanel from "@/components/chat/ChatPanel";
import type { UploadResponse } from "@/lib/types";

export default function Home() {
  const router = useRouter();
  const [sessionId, setSessionId] = useState<string>();
  const [uploads, setUploads] = useState<UploadResponse[]>([]);
  const [selected, setSelected] = useState<Set<string>>(new Set());

  const sessionIdRef = useRef<string>();

  const handleUploaded = useCallback((res: UploadResponse) => {
    if (!sessionIdRef.current) {
      sessionIdRef.current = res.session_id;
      setSessionId(res.session_id);
    }
    setUploads((prev) => [...prev, res]);
  }, []);

  const toggle = (id: string) => {
    setSelected((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  };

  const selectedIds = uploads
    .filter((u) => selected.has(u.document_id))
    .map((u) => u.document_id);

  const overlaps = useMemo(
    () => detectOverlaps(uploads, selected),
    [uploads, selected]
  );
  const hasOverlap = overlaps.length > 0;

  const duplicateIds = useMemo(() => {
    const sel = uploads.filter((u) => selected.has(u.document_id));
    const titleMap = new Map<string, string[]>();
    for (const u of sel) {
      const title = u.extract?.course_title;
      if (!title) continue;
      const arr = titleMap.get(title) || [];
      arr.push(u.document_id);
      titleMap.set(title, arr);
    }
    const ids: string[] = [];
    for (const arr of titleMap.values()) {
      if (arr.length > 1) ids.push(...arr);
    }
    return ids;
  }, [uploads, selected]);
  const hasDuplicate = duplicateIds.length > 0;

  return (
    <div className="space-y-8">
      <div className="text-center space-y-3">
        <h1 className="text-3xl font-bold">
          <span className="text-accent">Solar</span>Stage
        </h1>
        <p className="text-foreground/70">
          강의계획서를 업로드하여 교수별 비교와 마감 집중 주간을 분석하세요
        </p>
      </div>

      <FileUpload sessionId={sessionId} onUploaded={handleUploaded} />

      {uploads.length > 0 && (
        <div className="space-y-6">
          {/* Document list + Timetable side by side */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Left: document list */}
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <h2 className="text-lg font-semibold">업로드된 문서 ({uploads.length})</h2>
                {selected.size > 0 && (
                  <span className="text-sm text-accent">{selected.size}개 선택됨</span>
                )}
              </div>
              <div className="grid gap-2">
                {uploads.map((u, i) => {
                  const isSelected = selected.has(u.document_id);
                  const isConflict = overlaps.includes(u.document_id);
                  const isDuplicate = duplicateIds.includes(u.document_id);
                  return (
                    <div
                      key={u.document_id}
                      onClick={() => toggle(u.document_id)}
                      className={`rounded-lg px-4 py-3 flex items-center gap-3 cursor-pointer transition-colors border-2 ${
                        (isConflict || isDuplicate) && isSelected
                          ? "border-red-400 bg-red-50"
                          : isSelected
                          ? "border-accent bg-primary"
                          : "border-transparent bg-surface hover:border-surface-light"
                      }`}
                    >
                      <div
                        className={`w-5 h-5 rounded border-2 flex items-center justify-center flex-shrink-0 transition-colors ${
                          isSelected ? "border-accent bg-accent" : "border-surface-light"
                        }`}
                      >
                        {isSelected && (
                          <svg className="w-3 h-3 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={3}>
                            <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
                          </svg>
                        )}
                      </div>
                      <div className="flex-1 min-w-0">
                        <span className="text-accent font-mono text-sm">#{i + 1}</span>{" "}
                        <span>{u.extract?.course_title || "추출 중..."}</span>
                        {u.extract?.instructor?.name && (
                          <span className="text-foreground/50 text-sm ml-2">({u.extract.instructor.name})</span>
                        )}
                        {isConflict && isSelected && (
                          <span className="text-xs text-red-500 ml-2">시간 겹침</span>
                        )}
                        {isDuplicate && isSelected && (
                          <span className="text-xs text-red-500 ml-2">동일 과목</span>
                        )}
                      </div>
                      <span className="text-xs font-mono text-foreground/40">{u.document_id.slice(0, 8)}</span>
                    </div>
                  );
                })}
              </div>

              {/* Action buttons */}
              <div className="flex gap-3 flex-wrap">
                <button
                  disabled={selectedIds.length !== 2}
                  onClick={() => {
                    router.push(`/compare?a=${selectedIds[0]}&b=${selectedIds[1]}`);
                  }}
                  className={`px-5 py-2 rounded-lg transition-colors ${
                    selectedIds.length === 2
                      ? "bg-accent hover:bg-accent/80 text-white"
                      : "bg-surface-light text-foreground/30 cursor-not-allowed"
                  }`}
                >
                  Compare{selectedIds.length === 2 ? "" : " (2개 선택)"}
                </button>
                <button
                  disabled={selectedIds.length < 1 || hasOverlap || hasDuplicate}
                  onClick={() => {
                    router.push(`/deadline?ids=${selectedIds.join(",")}`);
                  }}
                  className={`px-5 py-2 rounded-lg transition-colors ${
                    selectedIds.length >= 1 && !hasOverlap && !hasDuplicate
                      ? "bg-accent hover:bg-accent/80 text-white"
                      : "bg-surface-light text-foreground/30 cursor-not-allowed"
                  }`}
                >
                  {hasOverlap
                    ? "Deadline Peak (시간 겹침)"
                    : hasDuplicate
                    ? "Deadline Peak (동일 과목)"
                    : selectedIds.length >= 1
                    ? `Deadline Peak (${selectedIds.length}개)`
                    : "Deadline Peak (1개 이상 선택)"}
                </button>
              </div>
            </div>

            {/* Right: timetable */}
            <Timetable uploads={uploads} selectedIds={selected} />
          </div>
        </div>
      )}

      {/* Chat Panel */}
      <ChatPanel sessionId={sessionId} />
    </div>
  );
}
