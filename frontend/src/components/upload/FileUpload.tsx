"use client";

import { useCallback, useRef, useState, useEffect } from "react";
import { uploadSyllabus } from "@/lib/api";
import type { UploadResponse } from "@/lib/types";

interface Props {
  sessionId?: string;
  onUploaded: (res: UploadResponse) => void;
}

export default function FileUpload({ sessionId, onUploaded }: Props) {
  const [dragging, setDragging] = useState(false);
  const [loading, setLoading] = useState(false);
  const [progress, setProgress] = useState({ current: 0, total: 0 });
  const [error, setError] = useState<string | null>(null);

  // useRef to always have the latest sessionId without stale closures
  const sessionIdRef = useRef(sessionId);
  useEffect(() => {
    sessionIdRef.current = sessionId;
  }, [sessionId]);

  const handleFiles = useCallback(
    async (files: FileList | null) => {
      if (!files?.length) return;
      const fileArr = Array.from(files);
      setLoading(true);
      setError(null);
      setProgress({ current: 0, total: fileArr.length });
      try {
        for (let i = 0; i < fileArr.length; i++) {
          setProgress({ current: i + 1, total: fileArr.length });
          const res = await uploadSyllabus(fileArr[i], sessionIdRef.current);
          // Update ref immediately so next file in batch uses same session
          if (!sessionIdRef.current) sessionIdRef.current = res.session_id;
          onUploaded(res);
        }
      } catch (e: unknown) {
        setError(e instanceof Error ? e.message : "Upload failed");
      } finally {
        setLoading(false);
        setProgress({ current: 0, total: 0 });
      }
    },
    [onUploaded]
  );

  return (
    <div
      onDragOver={(e) => {
        e.preventDefault();
        setDragging(true);
      }}
      onDragLeave={() => setDragging(false)}
      onDrop={(e) => {
        e.preventDefault();
        setDragging(false);
        handleFiles(e.dataTransfer.files);
      }}
      className={`border-2 border-dashed rounded-xl p-10 text-center transition-colors cursor-pointer ${
        dragging ? "border-accent bg-accent-light" : "border-surface-light hover:border-accent"
      }`}
    >
      <input
        type="file"
        accept=".pdf"
        multiple
        className="hidden"
        id="file-upload"
        onChange={(e) => handleFiles(e.target.files)}
      />
      <label htmlFor="file-upload" className="cursor-pointer">
        {loading ? (
          <div className="space-y-2">
            <p className="text-accent animate-pulse">
              분석 중... ({progress.current} / {progress.total})
            </p>
            <div className="w-full bg-surface-light rounded-full h-2 max-w-xs mx-auto">
              <div
                className="bg-accent h-2 rounded-full transition-all"
                style={{ width: `${(progress.current / progress.total) * 100}%` }}
              />
            </div>
          </div>
        ) : (
          <>
            <p className="text-lg font-medium">강의계획서 PDF를 드래그하거나 클릭하여 업로드</p>
            <p className="text-sm text-foreground/60 mt-2">여러 파일을 한번에 업로드할 수 있습니다</p>
          </>
        )}
      </label>
      {error && <p className="text-red-400 mt-3 text-sm">{error}</p>}
    </div>
  );
}
