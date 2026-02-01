"use client";

import { useEffect, useState, Suspense } from "react";
import { useSearchParams } from "next/navigation";
import { analyzeDeadlines } from "@/lib/api";
import type { DeadlineResult } from "@/lib/types";
import DeadlineChart from "@/components/deadline/DeadlineChart";
import EvidenceDrawer from "@/components/evidence/EvidenceDrawer";
import MarkdownText from "@/components/MarkdownText";

function DeadlineContent() {
  const params = useSearchParams();
  const idsParam = params.get("ids") || "";
  const docIds = idsParam ? idsParam.split(",") : [];

  const [result, setResult] = useState<DeadlineResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [evidenceRef, setEvidenceRef] = useState<string | null>(null);

  useEffect(() => {
    if (!docIds.length) return;
    setLoading(true);
    analyzeDeadlines(docIds)
      .then(setResult)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [idsParam]);

  if (!docIds.length) {
    return <p className="text-foreground/50">분석할 문서 ID가 필요합니다. 메인 페이지에서 업로드하세요.</p>;
  }

  if (loading) return <p className="text-accent animate-pulse">마감 집중 주간 분석 중...</p>;
  if (error) return <p className="text-red-400">{error}</p>;
  if (!result) return null;

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Deadline Peak 분석</h1>
      <p className="text-foreground/60 text-sm">분석 대상: {docIds.length}개 강의</p>

      <DeadlineChart
        weeklyLoads={result.weekly_loads}
        peakWeeks={result.peak_weeks}
        onEventClick={setEvidenceRef}
      />

      {result.summary && (
        <div className="bg-surface rounded-lg p-5 space-y-2">
          <div className="flex items-center gap-2">
            <h3 className="font-semibold">AI 요약</h3>
            {result.grounded != null && (
              <span
                className={`text-xs px-2 py-0.5 rounded ${
                  result.grounded ? "bg-green-500/20 text-green-300" : "bg-yellow-500/20 text-yellow-300"
                }`}
              >
                {result.grounded ? "근거 검증됨" : "근거 미검증"}
              </span>
            )}
          </div>
          <MarkdownText text={result.summary} />
        </div>
      )}

      <EvidenceDrawer evidenceRef={evidenceRef} onClose={() => setEvidenceRef(null)} />
    </div>
  );
}

export default function DeadlinePage() {
  return (
    <Suspense fallback={<p className="text-accent animate-pulse">로딩 중...</p>}>
      <DeadlineContent />
    </Suspense>
  );
}
