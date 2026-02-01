"use client";

import { useEffect, useState } from "react";
import { getEvidence } from "@/lib/api";
import type { EvidenceEntry } from "@/lib/types";

interface Props {
  evidenceRef: string | null;
  onClose: () => void;
}

export default function EvidenceDrawer({ evidenceRef, onClose }: Props) {
  const [data, setData] = useState<EvidenceEntry | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!evidenceRef) {
      setData(null);
      return;
    }
    setLoading(true);
    getEvidence(evidenceRef)
      .then(setData)
      .catch(() => setData(null))
      .finally(() => setLoading(false));
  }, [evidenceRef]);

  if (!evidenceRef) return null;

  return (
    <>
      <div className="fixed inset-0 bg-black/20 z-40" onClick={onClose} />
      <div className="fixed inset-y-0 right-0 w-[420px] bg-white shadow-2xl z-50 flex flex-col border-l border-surface-light">
        <div className="flex items-center justify-between px-5 py-4 border-b border-surface-light">
          <h3 className="font-semibold text-lg">근거 (Evidence)</h3>
          <button onClick={onClose} className="text-foreground/40 hover:text-foreground text-2xl leading-none">
            &times;
          </button>
        </div>
        <div className="flex-1 overflow-y-auto p-5">
          {loading ? (
            <p className="animate-pulse text-accent">로딩 중...</p>
          ) : data ? (
            <div className="space-y-5">
              {/* Document info */}
              {data.document_name && (
                <div className="bg-primary rounded-lg px-4 py-3">
                  <span className="text-xs text-foreground/50 block mb-1">문서</span>
                  <p className="font-medium text-sm">{data.document_name}</p>
                </div>
              )}

              {/* Field label + page */}
              <div className="flex gap-4">
                {data.field && (
                  <div className="flex-1">
                    <span className="text-xs text-foreground/50">항목</span>
                    <p className="text-sm font-medium mt-0.5">
                      <span className="inline-block bg-accent/10 text-accent px-2 py-0.5 rounded text-xs">
                        {data.field}
                      </span>
                    </p>
                  </div>
                )}
                {data.page != null && (
                  <div>
                    <span className="text-xs text-foreground/50">페이지</span>
                    <p className="text-accent font-mono font-bold mt-0.5">p.{data.page}</p>
                  </div>
                )}
              </div>

              {/* Quote - the main content */}
              {data.quote && (
                <div>
                  <span className="text-xs text-foreground/50 block mb-2">원문 내용</span>
                  <div className="bg-surface rounded-lg p-4 border-l-4 border-accent">
                    <p className="text-sm leading-relaxed whitespace-pre-wrap">{data.quote}</p>
                  </div>
                </div>
              )}

              {/* Document ID */}
              <div className="pt-3 border-t border-surface-light">
                <span className="text-xs text-foreground/40">문서 ID</span>
                <p className="font-mono text-xs text-foreground/40 break-all">{data.document_id}</p>
              </div>
            </div>
          ) : (
            <p className="text-foreground/40">근거를 찾을 수 없습니다.</p>
          )}
        </div>
      </div>
    </>
  );
}
