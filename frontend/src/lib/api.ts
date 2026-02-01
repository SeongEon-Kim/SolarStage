import type { UploadResponse, ComparisonResult, DeadlineResult, EvidenceEntry, ChatMessage } from "./types";

const BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export async function uploadSyllabus(file: File, sessionId?: string): Promise<UploadResponse> {
  const form = new FormData();
  form.append("file", file);
  if (sessionId) form.append("session_id", sessionId);

  const res = await fetch(`${BASE}/api/upload/syllabus`, { method: "POST", body: form });
  if (!res.ok) throw new Error(`Upload failed: ${res.status}`);
  return res.json();
}

export async function compareSyllabi(docIdA: string, docIdB: string): Promise<ComparisonResult> {
  const res = await fetch(`${BASE}/api/compare`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ document_id_a: docIdA, document_id_b: docIdB }),
  });
  if (!res.ok) throw new Error(`Compare failed: ${res.status}`);
  return res.json();
}

export async function analyzeDeadlines(docIds: string[]): Promise<DeadlineResult> {
  const res = await fetch(`${BASE}/api/deadline`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ document_ids: docIds }),
  });
  if (!res.ok) throw new Error(`Deadline analysis failed: ${res.status}`);
  return res.json();
}

export async function getEvidence(ref: string): Promise<EvidenceEntry> {
  const res = await fetch(`${BASE}/api/evidence/${ref}`);
  if (!res.ok) throw new Error(`Evidence fetch failed: ${res.status}`);
  return res.json();
}

export async function chatStream(
  message: string,
  sessionId: string,
  history: { role: string; content: string }[],
  onToken: (content: string) => void,
  onToolStart?: (tool: string) => void,
  onToolEnd?: (tool: string) => void,
  onDone?: () => void,
) {
  const res = await fetch(`${BASE}/api/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message, session_id: sessionId, history }),
  });
  if (!res.ok) throw new Error(`Chat failed: ${res.status}`);
  if (!res.body) throw new Error("No response body");

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  let currentEvent = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });

    const lines = buffer.split("\n");
    buffer = lines.pop() || "";

    for (const line of lines) {
      if (line.startsWith("event: ")) {
        currentEvent = line.slice(7).trim();
        continue;
      }
      if (line.startsWith("data: ")) {
        const raw = line.slice(6);
        if (currentEvent === "done") {
          onDone?.();
          continue;
        }
        try {
          const data = JSON.parse(raw);
          if (currentEvent === "token" && data.content) {
            onToken(data.content);
          } else if (currentEvent === "tool_start" && data.tool) {
            onToolStart?.(data.tool);
          } else if (currentEvent === "tool_end" && data.tool) {
            onToolEnd?.(data.tool);
          }
        } catch {
          // ignore parse errors
        }
        currentEvent = "";
      }
    }
  }
  onDone?.();
}
