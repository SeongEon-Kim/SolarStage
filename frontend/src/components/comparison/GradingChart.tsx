"use client";

import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Legend } from "recharts";
import type { ComparisonRow } from "@/lib/types";

interface Props {
  rows: ComparisonRow[];
  labelA: string;
  labelB: string;
}

export default function GradingChart({ rows, labelA, labelB }: Props) {
  const data = rows
    .filter((r) => r.syllabus_a !== "-" || r.syllabus_b !== "-")
    .map((r) => ({
      name: r.item,
      [labelA]: parseFloat(r.syllabus_a?.replace("%", "") || "0") || 0,
      [labelB]: parseFloat(r.syllabus_b?.replace("%", "") || "0") || 0,
    }));

  if (!data.length) return null;

  return (
    <div className="h-64">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} layout="vertical" margin={{ left: 20, right: 20 }}>
          <XAxis type="number" domain={[0, 50]} unit="%" stroke="#1D2334" fontSize={12} />
          <YAxis type="category" dataKey="name" width={100} stroke="#1D2334" fontSize={12} />
          <Tooltip
            contentStyle={{ background: "#fff", border: "1px solid #E2E5F0", borderRadius: 8 }}
            formatter={(value) => `${value}%`}
          />
          <Legend />
          <Bar dataKey={labelA} fill="#775BEA" radius={[0, 4, 4, 0]} barSize={16} />
          <Bar dataKey={labelB} fill="#ECEFFD" stroke="#775BEA" strokeWidth={1} radius={[0, 4, 4, 0]} barSize={16} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
