"use client";

import type { ComparisonRow } from "@/lib/types";

interface Props {
  title: string;
  rows: ComparisonRow[];
  labelA: string;
  labelB: string;
  onEvidenceClick: (ref: string) => void;
}

function EvidenceButton({ ref_id, onClick }: { ref_id?: string | null; onClick: (r: string) => void }) {
  if (!ref_id) return null;
  return (
    <button
      onClick={() => onClick(ref_id)}
      className="ml-2 text-xs text-accent hover:underline"
      title="근거 보기"
    >
      [근거]
    </button>
  );
}

export default function ComparisonTable({ title, rows, labelA, labelB, onEvidenceClick }: Props) {
  if (!rows.length) return null;

  return (
    <div className="mb-8">
      <h3 className="text-lg font-semibold mb-3">{title}</h3>
      <div className="overflow-x-auto rounded-lg border border-surface-light">
        <table className="w-full text-sm">
          <thead>
            <tr className="bg-surface-light">
              <th className="text-left px-4 py-2">항목</th>
              <th className="text-left px-4 py-2">{labelA}</th>
              <th className="text-left px-4 py-2">{labelB}</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row, i) => (
              <tr key={i} className="border-t border-surface-light hover:bg-surface/50">
                <td className="px-4 py-2 font-medium">{row.item}</td>
                <td className="px-4 py-2">
                  {row.syllabus_a || "-"}
                  <EvidenceButton ref_id={row.evidence_ref_a} onClick={onEvidenceClick} />
                </td>
                <td className="px-4 py-2">
                  {row.syllabus_b || "-"}
                  <EvidenceButton ref_id={row.evidence_ref_b} onClick={onEvidenceClick} />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
