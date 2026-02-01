"use client";

/**
 * Simple markdown-like text renderer.
 * Supports **bold**, numbered lists (1. ...), and line breaks.
 */
export default function MarkdownText({ text }: { text: string }) {
  const lines = text.split(/\n/);

  return (
    <div className="text-sm leading-relaxed space-y-2">
      {lines.map((line, i) => {
        if (!line.trim()) return null;
        // Replace **bold** with <strong>
        const parts = line.split(/(\*\*[^*]+\*\*)/g).map((part, j) => {
          if (part.startsWith("**") && part.endsWith("**")) {
            return <strong key={j} className="font-semibold">{part.slice(2, -2)}</strong>;
          }
          return <span key={j}>{part}</span>;
        });

        // Check if it's a numbered list item
        const listMatch = line.match(/^(\d+)\.\s+/);
        if (listMatch) {
          return (
            <div key={i} className="flex gap-2">
              <span className="text-accent font-semibold flex-shrink-0">{listMatch[1]}.</span>
              <p>{parts}</p>
            </div>
          );
        }

        return <p key={i}>{parts}</p>;
      })}
    </div>
  );
}
