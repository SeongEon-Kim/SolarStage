"use client";

import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell } from "recharts";
import type { WeeklyLoad } from "@/lib/types";

interface Props {
  weeklyLoads: WeeklyLoad[];
  peakWeeks: number[];
  onEventClick: (ref: string) => void;
}

export default function DeadlineChart({ weeklyLoads, peakWeeks, onEventClick }: Props) {
  const data = weeklyLoads.map((wl) => ({
    name: `${wl.week}주`,
    score: wl.score,
    week: wl.week,
    events: wl.events,
  }));

  return (
    <div className="space-y-6">
      <div className="h-72">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={data}>
            <XAxis dataKey="name" stroke="#1D2334" fontSize={12} />
            <YAxis stroke="#1D2334" fontSize={12} />
            <Tooltip
              contentStyle={{ background: "#ffffff", border: "1px solid #E2E5F0", borderRadius: 8, color: "#1D2334" }}
            />
            <Bar dataKey="score" radius={[4, 4, 0, 0]}>
              {data.map((entry, i) => (
                <Cell
                  key={i}
                  fill={peakWeeks.includes(entry.week) ? "#775BEA" : "#ECEFFD"}
                />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>

      <div>
        <h3 className="text-lg font-semibold mb-3">피크 주간 이벤트</h3>
        <div className="grid gap-3">
          {weeklyLoads
            .filter((wl) => peakWeeks.includes(wl.week))
            .map((wl) => (
              <div key={wl.week} className="bg-surface rounded-lg p-4 border border-accent/30">
                <div className="flex items-center gap-2 mb-2">
                  <span className="bg-accent text-white text-xs px-2 py-0.5 rounded font-bold">
                    {wl.week}주차
                  </span>
                  <span className="text-sm text-foreground/60">부하 점수: {wl.score}</span>
                </div>
                <ul className="space-y-1">
                  {wl.events.map((ev, j) => (
                    <li key={j} className="text-sm flex items-center gap-2">
                      <span className="text-accent/80">{ev.course_title}</span>
                      <span className="text-foreground/50">|</span>
                      <span>{ev.title}</span>
                      <span className="text-xs text-foreground/40">({ev.event_type})</span>
                      {ev.evidence_ref && (
                        <button
                          onClick={() => onEventClick(ev.evidence_ref!)}
                          className="text-xs text-accent hover:underline"
                        >
                          [근거]
                        </button>
                      )}
                    </li>
                  ))}
                </ul>
              </div>
            ))}
        </div>
      </div>
    </div>
  );
}
