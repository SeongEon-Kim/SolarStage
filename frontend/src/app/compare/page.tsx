"use client";

import { useEffect, useState, Suspense } from "react";
import { useSearchParams } from "next/navigation";
import { compareSyllabi } from "@/lib/api";
import type { ComparisonResult } from "@/lib/types";
import ComparisonTable from "@/components/comparison/ComparisonTable";
import GradingChart from "@/components/comparison/GradingChart";
import EvidenceDrawer from "@/components/evidence/EvidenceDrawer";
import MarkdownText from "@/components/MarkdownText";

function CompareContent() {
  const params = useSearchParams();
  const docA = params.get("a") || "";
  const docB = params.get("b") || "";

  const [result, setResult] = useState<ComparisonResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [evidenceRef, setEvidenceRef] = useState<string | null>(null);

  useEffect(() => {
    if (!docA || !docB) return;
    setLoading(true);
    compareSyllabi(docA, docB)
      .then(setResult)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [docA, docB]);

  if (!docA || !docB) {
    return <p className="text-foreground/50">비교할 두 문서의 ID가 필요합니다. 메인 페이지에서 업로드하세요.</p>;
  }

  if (loading) return <p className="text-accent animate-pulse">비교 분석 중...</p>;
  if (error) return <p className="text-red-400">{error}</p>;
  if (!result) return null;

  return (
    <div className="space-y-8">
      <h1 className="text-2xl font-bold">강의계획서 비교</h1>

      {/* AI 요약 (상단) */}
      {result.summary && (
        <div className="bg-primary rounded-lg p-5 space-y-2 border border-accent/20">
          <div className="flex items-center gap-2">
            <h3 className="font-semibold">AI 요약</h3>
            {result.grounded != null && (
              <span
                className={`text-xs px-2 py-0.5 rounded ${
                  result.grounded ? "bg-green-100 text-green-700" : "bg-yellow-100 text-yellow-700"
                }`}
              >
                {result.grounded ? "근거 검증됨" : "근거 미검증"}
              </span>
            )}
          </div>
          <MarkdownText text={result.summary} />
        </div>
      )}

      {/* 기본 정보 비교 */}
      <ComparisonTable
        title="기본 정보 비교"
        rows={result.overview_comparison}
        labelA={result.label_a}
        labelB={result.label_b}
        onEvidenceClick={setEvidenceRef}
      />

      {/* 배점 비교 - 차트 + 테이블 */}
      <div className="space-y-4">
        <h3 className="text-lg font-semibold">성적 배점 비교</h3>
        <GradingChart
          rows={result.grading_comparison}
          labelA={result.label_a}
          labelB={result.label_b}
        />
        <ComparisonTable
          title=""
          rows={result.grading_comparison}
          labelA={result.label_a}
          labelB={result.label_b}
          onEvidenceClick={setEvidenceRef}
        />
      </div>

      {/* 주차별 비교 */}
      <ComparisonTable
        title="주차별 학습 계획 비교"
        rows={result.weekly_comparison}
        labelA={result.label_a}
        labelB={result.label_b}
        onEvidenceClick={setEvidenceRef}
      />

      <EvidenceDrawer evidenceRef={evidenceRef} onClose={() => setEvidenceRef(null)} />
    </div>
  );
}

export default function ComparePage() {
  return (
    <Suspense fallback={<p className="text-accent animate-pulse">로딩 중...</p>}>
      <CompareContent />
    </Suspense>
  );
}
