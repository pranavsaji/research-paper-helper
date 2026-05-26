"use client";

import { useState } from "react";
import { Textarea } from "@/components/ui/textarea";

interface DiffLine {
  type: "add" | "remove" | "context";
  text: string;
}

interface SectionEditorProps {
  sectionName: string;
  content: string;
  review?: {
    quality_score: number;
    issues: number;
    figure_suggestions: string[];
  };
  diff?: DiffLine[];
  onFeedback: (section: string, feedback: string) => void;
  isProcessing?: boolean;
}

export function SectionEditor({
  sectionName,
  content,
  review,
  diff,
  onFeedback,
  isProcessing,
}: SectionEditorProps) {
  const [feedback, setFeedback] = useState("");
  const [showFeedback, setShowFeedback] = useState(false);
  const [showDiff, setShowDiff] = useState(false);

  const score = review?.quality_score ?? null;
  const scoreColor =
    score === null ? "" :
    score >= 8 ? "bg-emerald-100 text-emerald-700 border-emerald-200" :
    score >= 6 ? "bg-amber-100 text-amber-700 border-amber-200" :
    "bg-red-100 text-red-700 border-red-200";

  const hasDiff = diff && diff.length > 0;
  const wordCount = content ? content.trim().split(/\s+/).length : 0;

  return (
    <div className="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
      {/* Header */}
      <div className="flex items-center justify-between px-5 py-3 bg-slate-50 border-b border-slate-200">
        <div className="flex items-center gap-3">
          <h3 className="font-bold text-sm text-gray-900 tracking-wide uppercase">{sectionName}</h3>
          {score !== null && (
            <span className={`text-xs font-semibold px-2 py-0.5 rounded-full border ${scoreColor}`}>
              {score}/10
            </span>
          )}
          {review && review.issues > 0 && (
            <span className="text-xs text-gray-400">· {review.issues} issue{review.issues !== 1 ? "s" : ""}</span>
          )}
          {content && (
            <span className="text-xs text-gray-400">{wordCount.toLocaleString()} words</span>
          )}
          {isProcessing && (
            <span className="flex items-center gap-1.5 text-xs text-blue-600 font-medium">
              <span className="w-1.5 h-1.5 rounded-full bg-blue-500 animate-pulse" />
              Revising…
            </span>
          )}
        </div>
        <div className="flex items-center gap-2">
          {hasDiff && (
            <button
              onClick={() => setShowDiff(!showDiff)}
              className="text-xs font-medium px-2.5 py-1 rounded-lg bg-indigo-50 text-indigo-700 border border-indigo-200 hover:bg-indigo-100 transition-colors"
            >
              {showDiff ? "Hide Diff" : "View Diff"}
            </button>
          )}
          <button
            onClick={() => setShowFeedback(!showFeedback)}
            className={`text-xs font-semibold px-3 py-1.5 rounded-lg transition-colors ${
              showFeedback
                ? "bg-gray-200 text-gray-600"
                : "bg-blue-600 text-white hover:bg-blue-700"
            }`}
          >
            {showFeedback ? "Cancel" : "✏️ Edit Section"}
          </button>
        </div>
      </div>

      {/* Content */}
      <div className="px-6 py-5">
        {content ? (
          <div className="text-[15px] leading-[1.9] text-gray-800 font-serif whitespace-pre-wrap max-h-80 overflow-y-auto">
            {content}
          </div>
        ) : (
          <div className="flex items-center gap-2 py-4 text-gray-400">
            <svg className="animate-spin w-4 h-4 text-blue-400" viewBox="0 0 24 24" fill="none">
              <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"/>
              <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8z"/>
            </svg>
            <span className="text-sm italic">Writing section…</span>
          </div>
        )}
      </div>

      {/* Diff panel */}
      {showDiff && hasDiff && (
        <div className="border-t border-slate-100 px-4 py-3 bg-gray-50">
          <p className="text-xs font-semibold text-gray-500 uppercase mb-2">Changes</p>
          <div className="font-mono text-xs space-y-0.5 max-h-48 overflow-y-auto">
            {diff!.map((line, i) => (
              <div
                key={i}
                className={`px-2 py-0.5 rounded ${
                  line.type === "add" ? "bg-emerald-50 text-emerald-800" :
                  line.type === "remove" ? "bg-red-50 text-red-700 line-through opacity-60" :
                  "text-gray-500"
                }`}
              >
                <span className="select-none mr-2 opacity-50">
                  {line.type === "add" ? "+" : line.type === "remove" ? "−" : " "}
                </span>
                {line.text}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Figure suggestions */}
      {review?.figure_suggestions && review.figure_suggestions.length > 0 && (
        <div className="border-t border-slate-100 px-5 py-3 bg-sky-50/50">
          <p className="text-xs font-semibold text-sky-700 mb-1.5">📊 Figure / Table Suggestions</p>
          <ul className="space-y-1">
            {review.figure_suggestions.map((s, i) => (
              <li key={i} className="text-xs text-sky-700">{s}</li>
            ))}
          </ul>
        </div>
      )}

      {/* Feedback panel */}
      {showFeedback && (
        <div className="border-t border-blue-100 p-4 bg-blue-50/40 space-y-3">
          <p className="text-xs font-semibold text-blue-800">What should change in this section?</p>
          <Textarea
            placeholder={`e.g. "Add more experimental detail", "Strengthen the argument", "Make it more concise"`}
            value={feedback}
            onChange={(e) => setFeedback(e.target.value)}
            rows={3}
            className="text-sm bg-white border-blue-200 focus:border-blue-400 resize-none"
          />
          <button
            disabled={!feedback.trim() || isProcessing}
            onClick={() => {
              onFeedback(sectionName, feedback);
              setFeedback("");
              setShowFeedback(false);
            }}
            className="w-full py-2.5 rounded-xl text-sm font-semibold text-white transition-all disabled:opacity-40 disabled:cursor-not-allowed bg-blue-600 hover:bg-blue-700"
          >
            {isProcessing ? "Applying…" : "Apply Feedback"}
          </button>
        </div>
      )}
    </div>
  );
}
