"use client";

import { useState, useRef, useEffect } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { chatStream } from "@/lib/api";
import type { ChatMessage } from "@/lib/types";

interface ChatPanelProps {
  sessionId?: string;
}

const TOOL_LABELS: Record<string, string> = {
  compare_syllabi: "비교 분석 중...",
  analyze_deadlines: "마감 분석 중...",
  get_evidence: "근거 조회 중...",
};

export default function ChatPanel({ sessionId }: ChatPanelProps) {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [toolStatus, setToolStatus] = useState<string | null>(null);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, toolStatus]);

  const send = async () => {
    if (!input.trim() || !sessionId || loading) return;

    const userMsg: ChatMessage = { role: "user", content: input.trim() };
    setMessages((prev) => [...prev, userMsg]);
    setInput("");
    setLoading(true);
    setToolStatus(null);

    const history = messages.map((m) => ({ role: m.role === "tool" ? "assistant" : m.role, content: m.content }));

    let assistantContent = "";
    setMessages((prev) => [...prev, { role: "assistant", content: "" }]);

    try {
      await chatStream(
        userMsg.content,
        sessionId,
        history,
        (token) => {
          assistantContent += token;
          setMessages((prev) => {
            const updated = [...prev];
            updated[updated.length - 1] = { role: "assistant", content: assistantContent };
            return updated;
          });
        },
        (tool) => {
          setToolStatus(TOOL_LABELS[tool] || `${tool} 실행 중...`);
        },
        () => {
          setToolStatus(null);
        },
        () => {
          setLoading(false);
          setToolStatus(null);
        },
      );
    } catch {
      setMessages((prev) => {
        const updated = [...prev];
        updated[updated.length - 1] = { role: "assistant", content: "오류가 발생했습니다. 다시 시도해 주세요." };
        return updated;
      });
      setLoading(false);
      setToolStatus(null);
    }
  };

  return (
    <div className="rounded-xl border-2 border-surface-light bg-surface flex flex-col" style={{ height: 680 }}>
      <div className="px-4 py-3 border-b border-surface-light">
        <h3 className="font-semibold text-sm">AI 채팅 도우미</h3>
        <p className="text-xs text-foreground/50">자연어로 문서 비교, 마감 분석 등을 요청하세요</p>
      </div>

      <div className="flex-1 overflow-y-auto px-4 py-3 space-y-3">
        {messages.length === 0 && (
          <div className="text-center text-foreground/40 text-sm py-8">
            <p>예시: &quot;업로드된 문서 목록 보여줘&quot;</p>
            <p>예시: &quot;두 과목 비교해줘&quot;</p>
          </div>
        )}
        {messages.map((msg, i) => (
          <div key={i} className={`flex ${msg.role === "user" ? "justify-end" : "justify-start"}`}>
            <div
              className={`max-w-[80%] rounded-lg px-3 py-2 text-sm ${
                msg.role === "user"
                  ? "bg-accent text-white whitespace-pre-wrap"
                  : "bg-surface-light text-foreground prose prose-sm prose-invert max-w-none"
              }`}
            >
              {msg.role === "user" ? (
                msg.content
              ) : msg.content ? (
                <ReactMarkdown
                  remarkPlugins={[remarkGfm]}
                  components={{
                    table: ({ children }) => (
                      <table className="border-collapse text-xs my-2 w-full">{children}</table>
                    ),
                    th: ({ children }) => (
                      <th className="border border-surface-light px-2 py-1 bg-surface text-left font-semibold">{children}</th>
                    ),
                    td: ({ children }) => (
                      <td className="border border-surface-light px-2 py-1">{children}</td>
                    ),
                    code: ({ children }) => (
                      <code className="bg-surface rounded px-1 py-0.5 text-xs font-mono text-accent">{children}</code>
                    ),
                    p: ({ children }) => <p className="my-1">{children}</p>,
                    ul: ({ children }) => <ul className="list-disc pl-4 my-1">{children}</ul>,
                    ol: ({ children }) => <ol className="list-decimal pl-4 my-1">{children}</ol>,
                    li: ({ children }) => <li className="my-0.5">{children}</li>,
                    strong: ({ children }) => <strong className="font-semibold">{children}</strong>,
                  }}
                >
                  {msg.content}
                </ReactMarkdown>
              ) : (
                loading && i === messages.length - 1 ? "..." : ""
              )}
            </div>
          </div>
        ))}
        {toolStatus && (
          <div className="flex justify-start">
            <div className="bg-surface-light rounded-lg px-3 py-2 text-sm text-accent animate-pulse">
              {toolStatus}
            </div>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      <div className="px-4 py-3 border-t border-surface-light">
        {!sessionId ? (
          <p className="text-xs text-foreground/40 text-center">먼저 문서를 업로드하세요</p>
        ) : (
          <form
            onSubmit={(e) => {
              e.preventDefault();
              send();
            }}
            className="flex gap-2"
          >
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="메시지를 입력하세요..."
              disabled={loading}
              className="flex-1 rounded-lg border border-surface-light bg-background px-3 py-2 text-sm outline-none focus:border-accent disabled:opacity-50"
            />
            <button
              type="submit"
              disabled={loading || !input.trim()}
              className="px-4 py-2 rounded-lg bg-accent text-white text-sm hover:bg-accent/80 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
            >
              전송
            </button>
          </form>
        )}
      </div>
    </div>
  );
}
