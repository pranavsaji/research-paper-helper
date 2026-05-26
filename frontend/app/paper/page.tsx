"use client";

import { useEffect, useState, useCallback, useRef, Suspense } from "react";
import { useSearchParams } from "next/navigation";
import { SectionEditor } from "@/components/SectionEditor";
import { API_BASE, streamWriting, streamFeedback, downloadFile, type SSEEvent } from "@/lib/api";

interface AgentEvent {
  id: string;
  agent: string;
  status: "running" | "done" | "error";
  message: string;
  timestamp: Date;
  result?: Record<string, unknown>;
}

interface SectionData {
  content: string;
  review?: { quality_score: number; issues: number; figure_suggestions: string[] };
  diff?: { type: "add" | "remove" | "context"; text: string }[];
  isStreaming: boolean;
}

// ─── Analysis types ───────────────────────────────────────────────────────────

interface AiSignal {
  key: string;
  label: string;
  score: number;
  weight: number;
  detail: string;
  tone: "good" | "bad" | "warn";
}

interface AiDetectionResult {
  ai_score: number;
  verdict: string;
  confidence: number;
  signals: AiSignal[];
  stats?: Record<string, unknown>;
}

interface QualityDimension {
  name: string;
  score: number;
  comment?: string;
}

interface QualityScore {
  overall_score: number;
  dimensions: QualityDimension[];
  strengths: string[];
  weaknesses: string[];
  improvement_suggestions: string[];
}

interface ConferenceFinder {
  us_conferences: Array<{ name: string; acronym?: string; deadline?: string; url?: string; scope?: string; ranking?: string }>;
  international_conferences: Array<{ name: string; acronym?: string; deadline?: string; url?: string; scope?: string; ranking?: string }>;
  journals: Array<{ name: string; impact_factor?: string; deadline?: string; url?: string; scope?: string }>;
}

interface FigurePrompt {
  section: string;
  figure_title: string;
  figure_type: string;
  placement_hint: string;
  caption: string;
  dalle_prompt: string;
  midjourney_prompt: string;
  sd_prompt: string;
  latex_placeholder: string;
}

interface AnalysisData {
  ai_detection?: AiDetectionResult;
  quality_score?: QualityScore;
  conferences?: ConferenceFinder;
  figures?: FigurePrompt[];
}

// ─── Analysis display components ──────────────────────────────────────────────

const SIGNAL_FIX: Record<string, string> = {
  dash: 'Replace every — and – with a comma, colon, semicolon, or split the sentence in two.',
  tricolon: 'Break "A, B, and C" list patterns into individual sentences or prose descriptions.',
  antithesis: 'Remove "not X but Y" / "not only X but also Y" constructions; rewrite as direct statements.',
  vocab: 'Replace AI-clichés: "delve into"→"examine", "realm of"→remove, "pivotal role"→"central function", "leverage"→"use".',
  rhetoric: 'Delete vague importance framing ("it is crucial to note"). Replace with a specific fact or citation.',
  transitions: 'Reduce "furthermore/moreover/additionally". Use "however", "consequently", "specifically" or start directly.',
  copula: 'Restore natural is/are/was constructions where the prose sounds awkward without them.',
  repetition: 'Rephrase 3+ repeated 3-word sequences. Vary the wording at each occurrence.',
  diversity: 'Introduce synonyms for overused terms. Vary sentence openers.',
  burstiness: 'Add short 8–12 word sentences between longer ones. Mix rhythm.',
  punchy: 'Expand isolated one-sentence paragraphs into full analytical points.',
  perplexity: 'Replace predictable word sequences with more specific or idiomatic phrasing.',
};

function AiScoreDisplay({ data }: { data: AiDetectionResult }) {
  const score = data.ai_score;
  const barColor = score >= 70 ? "bg-red-500" : score >= 40 ? "bg-amber-500" : "bg-emerald-500";
  const bgColor = score >= 70 ? "bg-red-50 border-red-200" : score >= 40 ? "bg-amber-50 border-amber-200" : "bg-emerald-50 border-emerald-200";
  const textColor = score >= 70 ? "text-red-700" : score >= 40 ? "text-amber-700" : "text-emerald-700";

  const signals = data.signals || [];
  const bad = signals.filter((s) => s.tone === "bad");
  const warn = signals.filter((s) => s.tone === "warn");
  const good = signals.filter((s) => s.tone === "good");

  const SignalRow = ({ s, showFix }: { s: AiSignal; showFix: boolean }) => {
    const [open, setOpen] = useState(false);
    const dot = s.tone === "bad" ? "bg-red-500" : s.tone === "warn" ? "bg-amber-400" : "bg-emerald-500";
    const bg = s.tone === "bad" ? "bg-red-50 border-red-200" : s.tone === "warn" ? "bg-amber-50 border-amber-200" : "bg-gray-50 border-gray-200";
    const fix = SIGNAL_FIX[s.key];
    return (
      <div className={`rounded-xl border overflow-hidden ${bg}`}>
        <button onClick={() => setOpen((o) => !o)} className="w-full flex items-start gap-3 px-4 py-3 text-left">
          <span className={`w-2.5 h-2.5 rounded-full mt-1 flex-shrink-0 ${dot}`} />
          <div className="flex-1 min-w-0">
            <p className="text-sm font-semibold text-gray-900">{s.label}</p>
            <p className="text-xs text-gray-500 mt-0.5 leading-relaxed">{s.detail}</p>
          </div>
          <span className="text-xs text-gray-400 flex-shrink-0 mt-0.5">weight {Math.round(s.weight * 100)}%</span>
          {showFix && fix && (
            <svg className={`w-4 h-4 text-gray-400 flex-shrink-0 mt-0.5 transition-transform ${open ? "rotate-180" : ""}`} fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
            </svg>
          )}
        </button>
        {open && fix && (
          <div className="px-4 pb-3 border-t border-current/10">
            <p className="text-xs font-semibold text-blue-700 mb-1 mt-2">How to fix:</p>
            <p className="text-xs text-gray-700 leading-relaxed">{fix}</p>
          </div>
        )}
      </div>
    );
  };

  return (
    <div className="space-y-5">
      {/* Score header */}
      <div className={`rounded-2xl border p-5 ${bgColor}`}>
        <div className="flex items-center justify-between mb-3">
          <div>
            <p className="text-sm font-semibold text-gray-500 uppercase tracking-wide">AI Content Score</p>
            <p className={`text-4xl font-bold mt-1 ${textColor}`}>{score}<span className="text-xl font-normal text-gray-400">/100</span></p>
            <p className="text-xs text-gray-400 mt-1">0 = clearly human · 100 = clearly AI-generated</p>
          </div>
          <div className="text-right">
            <p className={`text-xl font-bold ${textColor}`}>{data.verdict}</p>
            <p className="text-sm text-gray-500 mt-0.5">{data.confidence}% confidence</p>
          </div>
        </div>
        <div className="w-full h-3 bg-white/60 rounded-full overflow-hidden">
          <div className={`h-full rounded-full transition-all ${barColor}`} style={{ width: `${score}%` }} />
        </div>
      </div>

      {/* Bad signals — expandable with fix instructions */}
      {bad.length > 0 && (
        <div>
          <p className="text-xs font-semibold text-red-600 uppercase tracking-wide mb-2">
            Issues Found — click any row to see how to fix ({bad.length})
          </p>
          <div className="space-y-2">
            {bad.map((s) => <SignalRow key={s.key} s={s} showFix={true} />)}
          </div>
        </div>
      )}

      {/* Warn signals */}
      {warn.length > 0 && (
        <div>
          <p className="text-xs font-semibold text-amber-600 uppercase tracking-wide mb-2">
            Moderate Signals — worth reviewing ({warn.length})
          </p>
          <div className="space-y-2">
            {warn.map((s) => <SignalRow key={s.key} s={s} showFix={true} />)}
          </div>
        </div>
      )}

      {/* Clean signals */}
      {good.length > 0 && (
        <details className="group">
          <summary className="text-xs font-semibold text-emerald-600 uppercase tracking-wide mb-2 cursor-pointer list-none flex items-center gap-1">
            <svg className="w-3 h-3 transition-transform group-open:rotate-90" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7"/></svg>
            Clean signals — passed ({good.length})
          </summary>
          <div className="space-y-2 mt-2">
            {good.map((s) => <SignalRow key={s.key} s={s} showFix={false} />)}
          </div>
        </details>
      )}
    </div>
  );
}

function QualityDisplay({ data }: { data: QualityScore }) {
  const overall = data.overall_score ?? 0;
  const scoreColor = overall >= 75 ? "text-emerald-700" : overall >= 55 ? "text-amber-700" : "text-red-700";
  const dims = Array.isArray(data.dimensions) ? data.dimensions : [];

  return (
    <div className="space-y-5">
      {/* Overall */}
      <div className="bg-white border border-gray-200 rounded-2xl p-5">
        <div className="flex items-center justify-between mb-4">
          <div>
            <p className="text-sm font-semibold text-gray-500 uppercase tracking-wide">Overall Quality</p>
            <p className={`text-4xl font-bold mt-1 ${scoreColor}`}>{overall}<span className="text-xl font-normal text-gray-400">/100</span></p>
          </div>
        </div>
        {/* Dimension bars */}
        {dims.length > 0 && (
          <div className="space-y-3">
            {dims.map((dim) => {
              const pct = Math.min(100, Math.max(0, dim.score));
              const c = dim.score >= 75 ? "bg-emerald-500" : dim.score >= 55 ? "bg-amber-500" : "bg-red-500";
              return (
                <div key={dim.name}>
                  <div className="flex items-center gap-3 mb-0.5">
                    <span className="text-xs text-gray-600 w-44 flex-shrink-0">{dim.name}</span>
                    <div className="flex-1 h-2 bg-gray-100 rounded-full overflow-hidden">
                      <div className={`h-full rounded-full ${c}`} style={{ width: `${pct}%` }} />
                    </div>
                    <span className="text-xs font-semibold text-gray-700 w-8 text-right">{dim.score}</span>
                  </div>
                  {dim.comment && (
                    <p className="text-xs text-gray-400 ml-48 leading-relaxed">{dim.comment}</p>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* Strengths & Weaknesses */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {data.strengths && data.strengths.length > 0 && (
          <div className="bg-emerald-50 border border-emerald-200 rounded-2xl p-4">
            <p className="text-xs font-semibold text-emerald-700 uppercase tracking-wide mb-3">Strengths</p>
            <ul className="space-y-2">
              {data.strengths.map((s, i) => (
                <li key={i} className="flex gap-2 text-sm text-gray-700">
                  <span className="text-emerald-500 flex-shrink-0 mt-0.5">✓</span>{s}
                </li>
              ))}
            </ul>
          </div>
        )}
        {data.weaknesses && data.weaknesses.length > 0 && (
          <div className="bg-amber-50 border border-amber-200 rounded-2xl p-4">
            <p className="text-xs font-semibold text-amber-700 uppercase tracking-wide mb-3">Areas to Improve</p>
            <ul className="space-y-2">
              {data.weaknesses.map((w, i) => (
                <li key={i} className="flex gap-2 text-sm text-gray-700">
                  <span className="text-amber-500 flex-shrink-0 mt-0.5">→</span>{w}
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>

      {data.improvement_suggestions && data.improvement_suggestions.length > 0 && (
        <div className="bg-blue-50 border border-blue-200 rounded-2xl p-4">
          <p className="text-xs font-semibold text-blue-700 uppercase tracking-wide mb-3">Improvement Suggestions</p>
          <ul className="space-y-2">
            {data.improvement_suggestions.map((r, i) => (
              <li key={i} className="flex gap-2 text-sm text-gray-700">
                <span className="text-blue-500 flex-shrink-0 mt-0.5">{i + 1}.</span>{r}
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}

function ConferenceDisplay({ data }: { data: ConferenceFinder }) {
  const ConferenceRow = ({ item }: { item: { name: string; acronym?: string; deadline?: string; url?: string; scope?: string; ranking?: string } }) => (
    <div className="bg-white border border-gray-200 rounded-xl p-4">
      <div className="flex items-start justify-between gap-2">
        <div className="min-w-0">
          <div className="flex items-center gap-2 flex-wrap">
            <p className="font-semibold text-gray-900 text-sm">{item.name}</p>
            {item.acronym && <span className="text-xs bg-blue-100 text-blue-700 px-2 py-0.5 rounded-full font-semibold">{item.acronym}</span>}
            {item.ranking && <span className="text-xs bg-gray-100 text-gray-600 px-2 py-0.5 rounded-full">{item.ranking}</span>}
          </div>
          {item.scope && <p className="text-xs text-gray-500 mt-1 leading-relaxed">{item.scope}</p>}
        </div>
        {item.deadline && (
          <span className="text-xs font-medium bg-amber-50 text-amber-700 border border-amber-200 px-2 py-1 rounded-lg flex-shrink-0">
            Due: {item.deadline}
          </span>
        )}
      </div>
      {item.url && (
        <a href={item.url} target="_blank" rel="noopener noreferrer" className="text-xs text-blue-600 hover:underline mt-2 inline-block">
          {item.url}
        </a>
      )}
    </div>
  );

  return (
    <div className="space-y-6">
      {data.us_conferences && data.us_conferences.length > 0 && (
        <div>
          <p className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-3">US Conferences ({data.us_conferences.length})</p>
          <div className="space-y-2">
            {data.us_conferences.map((c, i) => <ConferenceRow key={i} item={c} />)}
          </div>
        </div>
      )}
      {data.international_conferences && data.international_conferences.length > 0 && (
        <div>
          <p className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-3">International Conferences ({data.international_conferences.length})</p>
          <div className="space-y-2">
            {data.international_conferences.map((c, i) => <ConferenceRow key={i} item={c} />)}
          </div>
        </div>
      )}
      {data.journals && data.journals.length > 0 && (
        <div>
          <p className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-3">Journals ({data.journals.length})</p>
          <div className="space-y-2">
            {(data.journals as Array<{ name: string; acronym?: string; deadline?: string; url?: string; scope?: string; impact_factor?: string }>).map((j, i) => (
              <div key={i} className="bg-white border border-gray-200 rounded-xl p-4">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <p className="font-semibold text-gray-900 text-sm">{j.name}</p>
                    {j.scope && <p className="text-xs text-gray-500 mt-1">{j.scope}</p>}
                  </div>
                  {j.impact_factor && (
                    <span className="text-xs font-semibold bg-emerald-50 text-emerald-700 border border-emerald-200 px-2 py-1 rounded-lg flex-shrink-0">
                      IF: {j.impact_factor}
                    </span>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

function FiguresDisplay({ figures }: { figures: FigurePrompt[] }) {
  const [copied, setCopied] = useState<string | null>(null);
  const [expanded, setExpanded] = useState<Record<number, string>>({});

  const copy = (text: string, key: string) => {
    navigator.clipboard.writeText(text);
    setCopied(key);
    setTimeout(() => setCopied(null), 2000);
  };

  const toggleExpand = (i: number, tool: string) =>
    setExpanded((prev) => ({ ...prev, [i]: prev[i] === tool ? "" : tool }));

  if (!figures.length) return (
    <div className="bg-white rounded-2xl border border-gray-200 py-16 text-center">
      <p className="text-gray-500 text-sm">No figure prompts generated yet.</p>
    </div>
  );

  return (
    <div className="space-y-5">
      <div className="bg-blue-50 border border-blue-200 rounded-2xl p-4">
        <p className="text-sm font-semibold text-blue-800">How to use these prompts</p>
        <p className="text-xs text-blue-700 mt-1 leading-relaxed">
          Copy any prompt below into DALL-E 3 (ChatGPT), Midjourney, or Stable Diffusion to generate the figure.
          Then save the image as the filename shown in the LaTeX placeholder and add it to your project folder.
        </p>
      </div>
      {figures.map((fig, i) => (
        <div key={i} className="bg-white border border-gray-200 rounded-2xl overflow-hidden shadow-sm">
          {/* Header */}
          <div className="px-5 py-4 bg-gray-50 border-b border-gray-200">
            <div className="flex items-start justify-between gap-3">
              <div>
                <div className="flex items-center gap-2 flex-wrap">
                  <span className="text-xs font-semibold text-gray-500 uppercase tracking-wide">{fig.section}</span>
                  <span className="text-xs bg-indigo-100 text-indigo-700 px-2 py-0.5 rounded-full font-medium capitalize">{fig.figure_type}</span>
                </div>
                <p className="font-bold text-gray-900 mt-1">{fig.figure_title}</p>
                {fig.placement_hint && (
                  <p className="text-xs text-gray-500 mt-0.5 italic">{fig.placement_hint}</p>
                )}
              </div>
            </div>
            <p className="text-xs text-gray-600 mt-2 leading-relaxed"><strong>Caption:</strong> {fig.caption}</p>
          </div>

          {/* Prompt tools */}
          <div className="p-5 space-y-3">
            {/* DALL-E */}
            <div>
              <div className="flex items-center justify-between mb-1.5">
                <button onClick={() => toggleExpand(i, "dalle")} className="text-xs font-semibold text-gray-700 hover:text-gray-900 flex items-center gap-1">
                  DALL-E 3 Prompt
                  <svg className={`w-3 h-3 transition-transform ${expanded[i] === "dalle" ? "rotate-180" : ""}`} fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7"/></svg>
                </button>
                <button onClick={() => copy(fig.dalle_prompt, `dalle-${i}`)} className="text-xs text-blue-600 hover:text-blue-800 font-medium">
                  {copied === `dalle-${i}` ? "Copied!" : "Copy"}
                </button>
              </div>
              {expanded[i] === "dalle" && (
                <div className="bg-gray-50 rounded-xl p-3 text-xs text-gray-700 leading-relaxed border border-gray-200">{fig.dalle_prompt}</div>
              )}
            </div>

            {/* Midjourney */}
            <div>
              <div className="flex items-center justify-between mb-1.5">
                <button onClick={() => toggleExpand(i, "mj")} className="text-xs font-semibold text-gray-700 hover:text-gray-900 flex items-center gap-1">
                  Midjourney Prompt
                  <svg className={`w-3 h-3 transition-transform ${expanded[i] === "mj" ? "rotate-180" : ""}`} fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7"/></svg>
                </button>
                <button onClick={() => copy(fig.midjourney_prompt, `mj-${i}`)} className="text-xs text-blue-600 hover:text-blue-800 font-medium">
                  {copied === `mj-${i}` ? "Copied!" : "Copy"}
                </button>
              </div>
              {expanded[i] === "mj" && (
                <div className="bg-gray-50 rounded-xl p-3 text-xs text-gray-700 leading-relaxed border border-gray-200">{fig.midjourney_prompt}</div>
              )}
            </div>

            {/* LaTeX */}
            <div>
              <div className="flex items-center justify-between mb-1.5">
                <button onClick={() => toggleExpand(i, "latex")} className="text-xs font-semibold text-gray-700 hover:text-gray-900 flex items-center gap-1">
                  LaTeX Placeholder
                  <svg className={`w-3 h-3 transition-transform ${expanded[i] === "latex" ? "rotate-180" : ""}`} fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7"/></svg>
                </button>
                <button onClick={() => copy(fig.latex_placeholder, `latex-${i}`)} className="text-xs text-blue-600 hover:text-blue-800 font-medium">
                  {copied === `latex-${i}` ? "Copied!" : "Copy"}
                </button>
              </div>
              {expanded[i] === "latex" && (
                <pre className="bg-gray-900 text-green-400 rounded-xl p-3 text-xs overflow-x-auto border border-gray-700">{fig.latex_placeholder}</pre>
              )}
            </div>
          </div>
        </div>
      ))}
    </div>
  );
}

// ─── Writing step card ─────────────────────────────────────────────────────────

function WritingStepCard({ event }: { event: AgentEvent }) {
  const isReview = event.agent === "ReviewAgent";
  const bg = isReview ? "bg-indigo-50 border-indigo-200" : event.status === "running" ? "bg-blue-50 border-blue-200" : "bg-white border-gray-200";
  return (
    <div className={`flex items-center gap-3 rounded-xl border px-4 py-2.5 text-sm ${bg}`}>
      {event.status === "running" ? (
        <span className="w-2 h-2 rounded-full bg-blue-500 animate-pulse flex-shrink-0" />
      ) : event.status === "error" ? (
        <span className="w-2 h-2 rounded-full bg-red-500 flex-shrink-0" />
      ) : (
        <span className="w-2 h-2 rounded-full bg-emerald-500 flex-shrink-0" />
      )}
      <span className="font-medium text-gray-700 truncate">{event.message}</span>
      {event.status === "done" && event.result && typeof event.result.quality_score === "number" && (
        <span className="ml-auto flex-shrink-0 text-xs font-semibold bg-emerald-100 text-emerald-700 px-2 py-0.5 rounded-full">
          {event.result.quality_score}/10
        </span>
      )}
    </div>
  );
}

// ─── Main page ─────────────────────────────────────────────────────────────────

type ActiveTab = "sections" | "ai_detection" | "quality" | "conferences" | "figures";

function PaperPageInner() {
  const searchParams = useSearchParams();
  const sessionId = searchParams.get("session") || "";
  const ideaId = parseInt(searchParams.get("idea") || "0");
  const notes = searchParams.get("notes") || "";

  const [agentEvents, setAgentEvents] = useState<AgentEvent[]>([]);
  const [sections, setSections] = useState<Record<string, SectionData>>({});
  const [currentSection, setCurrentSection] = useState("");
  const [isWriting, setIsWriting] = useState(false);
  const [isDone, setIsDone] = useState(false);
  const [error, setError] = useState("");
  const [feedbackSection, setFeedbackSection] = useState("");
  const [paperTitle, setPaperTitle] = useState("");
  const [totalSections, setTotalSections] = useState(0);
  const [doneSections, setDoneSections] = useState(0);
  const [activeTab, setActiveTab] = useState<ActiveTab>("sections");
  const [analysis, setAnalysis] = useState<AnalysisData | null>(null);
  const [loadingAnalysis, setLoadingAnalysis] = useState(false);
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [isEnhancing, setIsEnhancing] = useState(false);
  const [enhanceEvents, setEnhanceEvents] = useState<string[]>([]);
  const eventCounter = useRef(0);

  const handleSSEEvent = useCallback((evt: SSEEvent) => {
    const data = evt.data as Record<string, unknown>;

    if (evt.event === "agent_start") {
      const agent = data.agent as string;
      const message = data.message as string;
      setAgentEvents((prev) => [
        ...prev,
        { id: `${agent}-${++eventCounter.current}`, agent, status: "running", message, timestamp: new Date() },
      ]);
      if (agent === "WritingAgent" && message?.includes("Writing section:")) {
        const sname = message.replace("Writing section:", "").trim();
        setCurrentSection(sname);
        setSections((prev) => ({ ...prev, [sname]: { content: "", isStreaming: true } }));
      }
      if (agent === "WritingAgent" && message?.includes("abstract")) {
        setCurrentSection("Abstract");
        setSections((prev) => ({ ...prev, Abstract: { content: "", isStreaming: true } }));
      }
    }

    if (evt.event === "agent_done") {
      const agent = data.agent as string;
      const result = data.result as Record<string, unknown>;
      setAgentEvents((prev) =>
        prev.map((e) => e.agent === agent && e.status === "running" ? { ...e, status: "done", result } : e)
      );
      if (agent === "OutlineAgent" && result) {
        if (result.paper_title) setPaperTitle(result.paper_title as string);
        if (Array.isArray(result.sections)) setTotalSections(result.sections.length);
      }
      if (agent === "ReviewAgent") {
        const section = data.section as string;
        const reviewResult = result as { quality_score: number; issues: number; figure_suggestions: string[] };
        if (section) {
          setSections((prev) => ({ ...prev, [section]: { ...prev[section], review: reviewResult, isStreaming: false } }));
        }
      }
    }

    if (evt.event === "token") {
      const section = data.section as string;
      const text = data.text as string;
      if (section && text) {
        setSections((prev) => ({
          ...prev,
          [section]: { ...prev[section], content: (prev[section]?.content || "") + text, isStreaming: true },
        }));
      }
    }

    if (evt.event === "section_complete") {
      const section = data.section as string;
      const content = data.content as string;
      const diff = data.diff as SectionData["diff"];
      setSections((prev) => ({ ...prev, [section]: { ...prev[section], content, diff, isStreaming: false } }));
      setDoneSections((n) => n + 1);
    }

    if (evt.event === "pipeline_complete" && (data.state as string) === "DONE") {
      setIsDone(true);
      setIsWriting(false);
    }

    if (evt.event === "error") {
      setError((data.message as string) || "An error occurred");
    }
  }, []);

  useEffect(() => {
    if (!sessionId) return;
    if (!ideaId) {
      fetch(`${API_BASE}/api/research/${sessionId}`)
        .then((r) => r.json())
        .then((data) => {
          if (data.state === "DONE" && data.sections && Object.keys(data.sections).length) {
            if (data.outline?.paper_title) setPaperTitle(data.outline.paper_title);
            const s: Record<string, SectionData> = {};
            Object.entries(data.sections as Record<string, string>).forEach(([name, content]) => {
              s[name] = { content, isStreaming: false };
            });
            setSections(s);
            setTotalSections(Object.keys(s).length);
            setDoneSections(Object.keys(s).length);
            setIsDone(true);
          }
        })
        .catch(() => {});
      return;
    }
    setIsWriting(true);
    streamWriting(sessionId, ideaId, notes, handleSSEEvent,
      () => setIsWriting(false),
      (err) => { setError(err); setIsWriting(false); }
    );
  }, [sessionId, ideaId, notes, handleSSEEvent]);

  // Fetch analysis when user switches to those tabs
  useEffect(() => {
    if (!isDone || !sessionId) return;
    if (activeTab === "sections") return;
    if (analysis) return;
    setLoadingAnalysis(true);
    fetch(`${API_BASE}/api/research/${sessionId}/analysis`)
      .then((r) => r.json())
      .then((d) => setAnalysis(d))
      .catch(() => setAnalysis(null))
      .finally(() => setLoadingAnalysis(false));
  }, [isDone, sessionId, activeTab, analysis]);

  const handleRescore = useCallback(async () => {
    if (!sessionId) return;
    setAnalysis(null);
    setLoadingAnalysis(true);
    try {
      await fetch(`${API_BASE}/api/research/${sessionId}/rescore`, { method: "POST" });
      const d = await fetch(`${API_BASE}/api/research/${sessionId}/analysis`).then((r) => r.json());
      setAnalysis(d);
    } catch {
      setAnalysis(null);
    } finally {
      setLoadingAnalysis(false);
    }
  }, [sessionId]);

  const handleRegenerate = useCallback(() => {
    // Re-run the writing pipeline: go back to paper page with the same session + idea
    const ideaParam = ideaId ? `&idea=${ideaId}&notes=${encodeURIComponent(notes)}` : "";
    window.location.href = `/paper?session=${sessionId}${ideaParam}&regen=${Date.now()}`;
  }, [sessionId, ideaId, notes]);

  const handleEnhance = useCallback(async () => {
    if (!sessionId || isEnhancing) return;
    setIsEnhancing(true);
    setEnhanceEvents([]);
    setActiveTab("sections");

    const res = await fetch(`${API_BASE}/api/research/${sessionId}/enhance`, { method: "POST" });
    if (!res.ok || !res.body) { setIsEnhancing(false); return; }

    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    let buf = "";
    let pendingEvent = "message";

    try {
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buf += decoder.decode(value, { stream: true });
        const lines = buf.split("\n");
        buf = lines.pop() ?? "";
        for (const line of lines) {
          if (line.startsWith("event: ")) { pendingEvent = line.slice(7).trim(); }
          else if (line.startsWith("data: ")) {
            try {
              const d = JSON.parse(line.slice(6));
              if (pendingEvent === "agent_start") {
                setEnhanceEvents((prev) => [...prev, d.message || d.agent]);
              }
              if (pendingEvent === "section_complete") {
                const sname = d.section as string;
                const content = d.content as string;
                setSections((prev) => ({ ...prev, [sname]: { content, isStreaming: false } }));
              }
              if (pendingEvent === "token") {
                const sname = d.section as string;
                setSections((prev) => ({
                  ...prev,
                  [sname]: { ...(prev[sname] || { isStreaming: true }), content: (prev[sname]?.content || "") + d.text, isStreaming: true },
                }));
              }
              if (pendingEvent === "pipeline_complete") {
                setIsEnhancing(false);
                setAnalysis(null); // clear so analysis re-runs on enhanced text
              }
            } catch { /* skip */ }
            pendingEvent = "message";
          }
        }
      }
    } finally {
      reader.releaseLock();
      setIsEnhancing(false);
    }
  }, [sessionId, isEnhancing]);

  const handleFeedback = useCallback(
    (section: string, feedback: string) => {
      setFeedbackSection(section);
      setSections((prev) => ({ ...prev, [section]: { ...prev[section], isStreaming: true, content: "" } }));
      streamFeedback(sessionId, section, feedback, handleSSEEvent,
        () => setFeedbackSection(""),
        (err) => { setError(err); setFeedbackSection(""); }
      );
    },
    [sessionId, handleSSEEvent]
  );

  const progress = totalSections > 0 ? Math.round((doneSections / totalSections) * 100) : 0;
  const sectionNames = Object.keys(sections);

  const analysisTabs: { key: ActiveTab; label: string }[] = [
    { key: "sections", label: "Paper Sections" },
    { key: "ai_detection", label: "AI Detection" },
    { key: "quality", label: "Quality Score" },
    { key: "conferences", label: "Conferences" },
    { key: "figures", label: "AI Figures" },
  ];

  return (
    <div className="min-h-screen bg-gray-50">
      {/* ── Header ───────────────────────────────────────────────────────── */}
      <div className="bg-white border-b border-gray-200 sticky top-0 z-20 shadow-sm">
        <div className="max-w-6xl mx-auto px-6 py-4">
          <div className="flex items-start justify-between gap-4">
            <div className="min-w-0">
              <div className="flex items-center gap-2 mb-1">
                <a href="/" className="text-xs text-blue-600 hover:underline flex-shrink-0">← Home</a>
                <span className="text-gray-300 text-xs">/</span>
                <span className="text-xs text-gray-500">Writing</span>
              </div>
              <h1 className="text-xl font-bold text-gray-900 truncate">{paperTitle || "Generating Paper…"}</h1>
            </div>
            <div className="flex items-center gap-2 flex-shrink-0 flex-wrap justify-end">
              {isWriting && (
                <span className="inline-flex items-center gap-1.5 text-xs font-semibold bg-blue-600 text-white rounded-full px-3 py-1.5">
                  <span className="w-2 h-2 rounded-full bg-white animate-pulse" />
                  Writing…
                </span>
              )}
              {isDone && (
                <>
                  <button
                    onClick={() => window.open(`/paper/view?session=${sessionId}`, "_blank")}
                    className="text-xs font-semibold px-4 py-1.5 rounded-lg bg-indigo-600 text-white hover:bg-indigo-700"
                  >
                    View Paper
                  </button>
                  <button
                    onClick={handleEnhance}
                    disabled={isEnhancing}
                    className="text-xs font-semibold px-4 py-1.5 rounded-lg bg-blue-600 text-white hover:bg-blue-700 disabled:opacity-50"
                    title="AI-powered rewrite using detection signals and quality feedback"
                  >
                    {isEnhancing ? "Enhancing…" : "Enhance Paper"}
                  </button>
                  <button onClick={() => downloadFile(sessionId, "latex")} className="text-xs font-medium px-3 py-1.5 rounded-lg border border-gray-300 text-gray-600 hover:bg-gray-50">
                    LaTeX
                  </button>
                  <button onClick={() => downloadFile(sessionId, "bibtex")} className="text-xs font-medium px-3 py-1.5 rounded-lg border border-gray-300 text-gray-600 hover:bg-gray-50">
                    BibTeX
                  </button>
                  <a
                    href={`${API_BASE}/api/research/${sessionId}/download/docx`}
                    download="paper.docx"
                    className="text-xs font-medium px-3 py-1.5 rounded-lg border border-gray-300 text-gray-600 hover:bg-gray-50"
                  >
                    Word (.docx)
                  </a>
                  <button onClick={() => downloadFile(sessionId, "pdf")} className="text-xs font-semibold px-4 py-1.5 rounded-lg bg-blue-600 text-white hover:bg-blue-700">
                    Download PDF
                  </button>
                </>
              )}
            </div>
          </div>

          {isWriting && (
            <div className="mt-3">
              <div className="flex items-center justify-between text-xs text-gray-400 mb-1.5">
                <span className="text-blue-600 font-medium">{currentSection}</span>
                <span>{doneSections}/{totalSections || "?"} sections</span>
              </div>
              <div className="w-full h-1.5 bg-gray-100 rounded-full overflow-hidden">
                <div className="h-full bg-blue-500 rounded-full transition-all duration-500" style={{ width: `${progress}%` }} />
              </div>
            </div>
          )}
        </div>

        {/* Tab bar — only show analysis tabs when done */}
        {isDone && (
          <div className="max-w-6xl mx-auto px-6 border-t border-gray-100">
            <div className="flex gap-0">
              {analysisTabs.map((t) => (
                <button
                  key={t.key}
                  onClick={() => setActiveTab(t.key)}
                  className={`px-5 py-3 text-sm font-medium border-b-2 transition-colors ${
                    activeTab === t.key
                      ? "border-blue-600 text-blue-700"
                      : "border-transparent text-gray-500 hover:text-gray-700"
                  }`}
                >
                  {t.label}
                </button>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* ── Body ─────────────────────────────────────────────────────────── */}
      <div className="max-w-6xl mx-auto px-6 py-8">
        {error && (
          <div className="bg-red-50 border border-red-200 text-red-800 rounded-xl p-4 text-sm mb-6">
            <strong>Error:</strong> {error}
          </div>
        )}

        <div className="flex gap-6">
          {/* ── Left sidebar — writing progress (only when pipeline actually ran) */}
          {agentEvents.length > 0 && (isWriting || (isDone && sidebarOpen)) && activeTab === "sections" && (
            <div className="w-64 flex-shrink-0 hidden lg:block">
              <div className="bg-white rounded-2xl border border-gray-200 p-4 sticky top-32">
                <div className="flex items-center justify-between mb-3">
                  <p className="text-xs font-semibold text-gray-500 uppercase tracking-wide">Writing Progress</p>
                  {isDone && (
                    <button onClick={() => setSidebarOpen(false)} className="text-xs text-gray-400 hover:text-gray-600">×</button>
                  )}
                </div>
                <div className="space-y-1.5">
                  {agentEvents.map((e) => <WritingStepCard key={e.id} event={e} />)}
                </div>
              </div>
            </div>
          )}

          {/* Enhancement progress banner */}
          {isEnhancing && (
            <div className="fixed bottom-6 right-6 z-50 bg-white border border-blue-200 rounded-2xl shadow-xl p-4 w-80">
              <div className="flex items-center gap-2 mb-2">
                <svg className="animate-spin w-4 h-4 text-blue-500 flex-shrink-0" viewBox="0 0 24 24" fill="none">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"/>
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8z"/>
                </svg>
                <p className="text-sm font-semibold text-gray-800">Enhancing paper…</p>
              </div>
              <div className="space-y-1 max-h-32 overflow-y-auto">
                {enhanceEvents.map((msg, i) => (
                  <p key={i} className="text-xs text-gray-500 truncate">{msg}</p>
                ))}
              </div>
            </div>
          )}

          {/* ── Main content ─────────────────────────────────────────────── */}
          <div className="flex-1 min-w-0">
            {/* Sections tab */}
            {activeTab === "sections" && (
              <div className="space-y-5">
                {sectionNames.length === 0 && isWriting && (
                  <div className="bg-white rounded-2xl border border-gray-200 py-24 text-center shadow-sm">
                    <div className="w-14 h-14 rounded-full bg-blue-100 flex items-center justify-center mx-auto mb-4">
                      <svg className="animate-spin w-7 h-7 text-blue-500" viewBox="0 0 24 24" fill="none">
                        <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"/>
                        <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8z"/>
                      </svg>
                    </div>
                    <p className="text-lg font-semibold text-gray-700">Generating outline…</p>
                    <p className="text-sm text-gray-400 mt-1">Planning your paper structure</p>
                  </div>
                )}
                {sectionNames.map((sname) => {
                  const s = sections[sname];
                  return (
                    <SectionEditor
                      key={sname}
                      sectionName={sname}
                      content={s.content}
                      review={s.review}
                      diff={s.diff}
                      onFeedback={handleFeedback}
                      isProcessing={feedbackSection === sname}
                    />
                  );
                })}
              </div>
            )}

            {/* Analysis tabs */}
            {activeTab !== "sections" && (
              <div className="space-y-4">
                {/* Action bar — rescore + regenerate */}
                <div className="flex items-center justify-between bg-white border border-gray-200 rounded-xl px-4 py-3">
                  <p className="text-xs text-gray-500">
                    {loadingAnalysis ? "Running analysis…" : analysis ? "Analysis complete" : "Analysis pending"}
                  </p>
                  <div className="flex gap-2">
                    <button
                      onClick={handleRescore}
                      disabled={loadingAnalysis || isEnhancing}
                      className="text-xs font-medium px-3 py-1.5 rounded-lg border border-gray-300 text-gray-600 hover:bg-gray-50 disabled:opacity-40"
                    >
                      {loadingAnalysis ? "Rescoring…" : "Rescore"}
                    </button>
                    <button
                      onClick={handleEnhance}
                      disabled={isEnhancing || loadingAnalysis}
                      className="text-xs font-semibold px-3 py-1.5 rounded-lg bg-indigo-600 text-white hover:bg-indigo-700 disabled:opacity-40"
                      title="Rewrites every section using AI detection signals and quality score findings"
                    >
                      {isEnhancing ? "Enhancing…" : "Enhance Paper"}
                    </button>
                  </div>
                </div>

                {loadingAnalysis && (
                  <div className="bg-white rounded-2xl border border-gray-200 py-24 text-center">
                    <div className="w-12 h-12 rounded-full bg-blue-100 flex items-center justify-center mx-auto mb-4">
                      <svg className="animate-spin w-6 h-6 text-blue-500" viewBox="0 0 24 24" fill="none">
                        <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"/>
                        <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8z"/>
                      </svg>
                    </div>
                    <p className="text-gray-600 font-medium">Running analysis…</p>
                    <p className="text-gray-400 text-sm mt-1">This takes about 15–30 seconds</p>
                  </div>
                )}

                {!loadingAnalysis && !analysis && (
                  <div className="bg-white rounded-2xl border border-gray-200 py-16 text-center">
                    <p className="text-gray-500 text-sm">Click <strong>Rescore</strong> to run analysis.</p>
                  </div>
                )}

                {!loadingAnalysis && analysis && activeTab === "ai_detection" && (
                  analysis.ai_detection
                    ? <AiScoreDisplay data={analysis.ai_detection} />
                    : <div className="bg-white rounded-2xl border border-gray-200 py-16 text-center"><p className="text-gray-500 text-sm">AI detection not available.</p></div>
                )}
                {!loadingAnalysis && analysis && activeTab === "quality" && (
                  analysis.quality_score
                    ? <QualityDisplay data={analysis.quality_score} />
                    : <div className="bg-white rounded-2xl border border-gray-200 py-16 text-center"><p className="text-gray-500 text-sm">Quality score not available.</p></div>
                )}
                {!loadingAnalysis && analysis && activeTab === "conferences" && (
                  analysis.conferences
                    ? <ConferenceDisplay data={analysis.conferences} />
                    : <div className="bg-white rounded-2xl border border-gray-200 py-16 text-center"><p className="text-gray-500 text-sm">Conference data not available.</p></div>
                )}
                {!loadingAnalysis && analysis && activeTab === "figures" && (
                  <FiguresDisplay figures={analysis.figures || []} />
                )}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

export default function PaperPage() {
  return (
    <Suspense fallback={<div className="p-8 text-center text-gray-400 text-sm">Loading paper…</div>}>
      <PaperPageInner />
    </Suspense>
  );
}
