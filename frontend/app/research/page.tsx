"use client";

import { useEffect, useRef, useState, useCallback } from "react";
import { useSearchParams, useRouter } from "next/navigation";
import { Suspense } from "react";
import { IdeaSelector } from "@/components/IdeaSelector";
import { PaperCard } from "@/components/PaperCard";
import { VenueTable } from "@/components/VenueTable";
import { API_BASE, streamResearch, uploadPaper, type SSEEvent } from "@/lib/api";

interface AgentEvent {
  id: string;
  agent: string;
  status: "running" | "done" | "error";
  message: string;
  timestamp: Date;
  result?: Record<string, unknown>;
  startedAt: number;
  durationMs?: number;
}

const AGENT_LABELS: Record<string, string> = {
  TopicAnalyst: "Topic Analysis",
  LiteratureSearch: "Literature Search",
  BestPractices: "Best Practices",
  VenueRecommender: "Venue Recommendations",
  SynthesisAgent: "Literature Synthesis",
  IdeaGenerator: "Idea Generation",
};

const AGENT_COLORS: Record<string, { bg: string; border: string; badge: string; dot: string }> = {
  TopicAnalyst:     { bg: "bg-violet-50",  border: "border-violet-200", badge: "bg-violet-100 text-violet-700", dot: "bg-violet-500" },
  LiteratureSearch: { bg: "bg-blue-50",    border: "border-blue-200",   badge: "bg-blue-100 text-blue-700",     dot: "bg-blue-500" },
  BestPractices:    { bg: "bg-teal-50",    border: "border-teal-200",   badge: "bg-teal-100 text-teal-700",     dot: "bg-teal-500" },
  VenueRecommender: { bg: "bg-amber-50",   border: "border-amber-200",  badge: "bg-amber-100 text-amber-700",   dot: "bg-amber-500" },
  SynthesisAgent:   { bg: "bg-indigo-50",  border: "border-indigo-200", badge: "bg-indigo-100 text-indigo-700", dot: "bg-indigo-500" },
  IdeaGenerator:    { bg: "bg-emerald-50", border: "border-emerald-200",badge: "bg-emerald-100 text-emerald-700",dot: "bg-emerald-500" },
};

// ─── Per-agent result renderer ───────────────────────────────────────────────

function TopicAnalystResult({ result }: { result: Record<string, unknown> }) {
  const keywords = (result.keywords as string[]) || [];
  const sections = (result.section_structure as string[]) || [];
  return (
    <div className="space-y-4">
      <div className="flex flex-wrap gap-3">
        {!!result.domain && (
          <div className="bg-white border border-violet-200 rounded-xl px-4 py-2 text-sm">
            <span className="text-xs font-semibold text-violet-500 uppercase tracking-wide block mb-0.5">Domain</span>
            <span className="font-semibold text-gray-900">{result.domain as string}</span>
          </div>
        )}
        {!!result.format && (
          <div className="bg-white border border-violet-200 rounded-xl px-4 py-2 text-sm">
            <span className="text-xs font-semibold text-violet-500 uppercase tracking-wide block mb-0.5">Format</span>
            <span className="font-semibold text-gray-900">{(result.format as string).toUpperCase()}</span>
          </div>
        )}
        {!!result.citation_style && (
          <div className="bg-white border border-violet-200 rounded-xl px-4 py-2 text-sm">
            <span className="text-xs font-semibold text-violet-500 uppercase tracking-wide block mb-0.5">Citation Style</span>
            <span className="font-semibold text-gray-900">{result.citation_style as string}</span>
          </div>
        )}
      </div>
      {keywords.length > 0 && (
        <div>
          <p className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-2">Search Keywords</p>
          <div className="flex flex-wrap gap-2">
            {keywords.map((k) => (
              <span key={k} className="bg-violet-100 text-violet-800 text-sm px-3 py-1 rounded-full font-medium">{k}</span>
            ))}
          </div>
        </div>
      )}
      {sections.length > 0 && (
        <div>
          <p className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-2">Paper Structure</p>
          <div className="flex flex-wrap items-center gap-1.5">
            {sections.map((s, i) => (
              <span key={s} className="flex items-center gap-1.5">
                <span className="bg-white border border-violet-200 text-gray-700 text-sm px-3 py-1 rounded-lg font-medium">{s}</span>
                {i < sections.length - 1 && <span className="text-gray-300 text-xs">→</span>}
              </span>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

function LiteratureSearchResult({ result }: { result: Record<string, unknown> }) {
  const sources = (result.sources as string[]) || [];
  return (
    <div className="flex flex-wrap gap-4">
      <div className="bg-white border border-blue-200 rounded-xl px-6 py-4 text-center">
        <p className="text-3xl font-bold text-blue-700">{result.paper_count as number}</p>
        <p className="text-xs text-gray-500 mt-1 font-medium">Papers Found</p>
      </div>
      {sources.length > 0 && (
        <div className="flex-1 min-w-0">
          <p className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-2">Sources</p>
          <div className="flex flex-wrap gap-2">
            {sources.map((s) => (
              <span key={s} className="bg-blue-100 text-blue-800 text-sm px-3 py-1 rounded-full font-medium capitalize">{s}</span>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

function BestPracticesResult({ result }: { result: Record<string, unknown> }) {
  const toEntries = (obj: unknown): [string, string][] => {
    if (!obj || typeof obj !== "object") return [];
    return Object.entries(obj as Record<string, unknown>).map(([k, v]) => [k, String(v)]);
  };
  const entries = toEntries(result);
  if (entries.length === 0) return <p className="text-sm text-gray-500 italic">Best practices loaded.</p>;
  return (
    <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
      {entries.slice(0, 8).map(([k, v]) => (
        <div key={k} className="bg-white border border-teal-200 rounded-xl p-3">
          <p className="text-xs font-semibold text-teal-600 uppercase tracking-wide mb-1">{k.replace(/_/g, " ")}</p>
          <p className="text-sm text-gray-800 leading-relaxed">{v}</p>
        </div>
      ))}
    </div>
  );
}

function VenueResult({ result }: { result: Record<string, unknown> }) {
  const venues = (result.journals as unknown[] || result.conferences as unknown[] || []) as Record<string, unknown>[];
  if (!venues.length) {
    const allVenues = Object.values(result).flatMap((v) => (Array.isArray(v) ? v : [])) as Record<string, unknown>[];
    if (allVenues.length) return <VenueTable venues={result as Record<string, unknown[]>} />;
    return <p className="text-sm text-gray-500 italic">Venue recommendations loaded.</p>;
  }
  return <VenueTable venues={result as Record<string, unknown[]>} />;
}

function SynthesisResult({ result }: { result: Record<string, unknown> }) {
  const themes = (result.key_themes as { theme: string; description?: string }[]) || [];
  const gaps = (result.research_gaps as { gap: string; description?: string; importance?: string }[]) || [];
  return (
    <div className="space-y-5">
      {themes.length > 0 && (
        <div>
          <p className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-3">Key Themes Identified</p>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {themes.slice(0, 6).map((t, i) => (
              <div key={i} className="bg-white border border-indigo-200 rounded-xl p-3">
                <p className="font-semibold text-gray-900 text-sm">{t.theme}</p>
                {t.description && <p className="text-xs text-gray-500 mt-1 leading-relaxed">{t.description}</p>}
              </div>
            ))}
          </div>
        </div>
      )}
      {gaps.length > 0 && (
        <div>
          <p className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-3">Research Gaps Found ({gaps.length})</p>
          <div className="space-y-2">
            {gaps.map((g, i) => (
              <div key={i} className="flex gap-3 bg-white border border-indigo-200 rounded-xl p-3">
                <span className="flex-shrink-0 w-6 h-6 rounded-full bg-indigo-100 text-indigo-700 text-xs font-bold flex items-center justify-center">{i + 1}</span>
                <div>
                  <p className="font-semibold text-gray-900 text-sm">{g.gap}</p>
                  {g.description && <p className="text-xs text-gray-500 mt-0.5 leading-relaxed">{g.description}</p>}
                  {g.importance && <span className="inline-block mt-1 text-xs bg-indigo-50 text-indigo-700 px-2 py-0.5 rounded-full">{g.importance}</span>}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

function IdeaGeneratorResult({ count }: { count: number }) {
  return (
    <div className="flex items-center gap-4">
      <div className="bg-white border border-emerald-200 rounded-xl px-6 py-4 text-center">
        <p className="text-3xl font-bold text-emerald-700">{count}</p>
        <p className="text-xs text-gray-500 mt-1 font-medium">Research Ideas</p>
      </div>
      <p className="text-sm text-gray-600">Scroll down to review and select a research direction.</p>
    </div>
  );
}

function StepResultContent({ agent, result }: { agent: string; result: Record<string, unknown> }) {
  if (agent === "TopicAnalyst") return <TopicAnalystResult result={result} />;
  if (agent === "LiteratureSearch") return <LiteratureSearchResult result={result} />;
  if (agent === "BestPractices") return <BestPracticesResult result={result} />;
  if (agent === "VenueRecommender") return <VenueResult result={result} />;
  if (agent === "SynthesisAgent") return <SynthesisResult result={result} />;
  if (agent === "IdeaGenerator") return <IdeaGeneratorResult count={(result.ideas as unknown[])?.length ?? 0} />;
  return <pre className="text-xs text-gray-600 overflow-x-auto">{JSON.stringify(result, null, 2)}</pre>;
}

// ─── Step card ────────────────────────────────────────────────────────────────

function StepCard({ event, isLatest }: { event: AgentEvent; isLatest: boolean }) {
  const [expanded, setExpanded] = useState(true);
  const c = AGENT_COLORS[event.agent] || { bg: "bg-gray-50", border: "border-gray-200", badge: "bg-gray-100 text-gray-700", dot: "bg-gray-400" };
  const label = AGENT_LABELS[event.agent] || event.agent;
  const durationSec = event.durationMs != null ? (event.durationMs / 1000).toFixed(1) : null;

  return (
    <div className={`rounded-2xl border shadow-sm overflow-hidden transition-all ${c.bg} ${c.border} ${isLatest && event.status === "running" ? "ring-2 ring-offset-1 ring-blue-300" : ""}`}>
      {/* Card header */}
      <div className="flex items-center justify-between px-6 py-4 cursor-pointer" onClick={() => setExpanded((e) => !e)}>
        <div className="flex items-center gap-3">
          {/* Status indicator */}
          {event.status === "running" ? (
            <span className={`flex h-8 w-8 items-center justify-center rounded-full ${c.dot} shadow-sm`}>
              <span className="h-3 w-3 rounded-full bg-white animate-pulse" />
            </span>
          ) : event.status === "error" ? (
            <span className="flex h-8 w-8 items-center justify-center rounded-full bg-red-500 text-white text-sm font-bold shadow-sm">✕</span>
          ) : (
            <span className={`flex h-8 w-8 items-center justify-center rounded-full ${c.dot} text-white text-sm font-bold shadow-sm`}>✓</span>
          )}
          <div>
            <p className="font-bold text-gray-900 text-base">{label}</p>
            {event.status === "running" && (
              <p className="text-xs text-gray-500 mt-0.5">{event.message}</p>
            )}
          </div>
        </div>
        <div className="flex items-center gap-3">
          {event.status === "running" && (
            <span className={`text-xs font-semibold px-3 py-1 rounded-full ${c.badge} animate-pulse`}>Running…</span>
          )}
          {event.status === "done" && durationSec && (
            <span className="text-xs text-gray-400">{durationSec}s</span>
          )}
          {event.status === "done" && (
            <span className={`text-xs font-semibold px-3 py-1 rounded-full ${c.badge}`}>Complete</span>
          )}
          {event.status === "done" && (
            <svg className={`w-4 h-4 text-gray-400 transition-transform ${expanded ? "rotate-180" : ""}`} fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
            </svg>
          )}
        </div>
      </div>

      {/* Card body — only when done and expanded */}
      {event.status === "done" && expanded && event.result && (
        <div className="px-6 pb-5 border-t border-white/60">
          <div className="pt-4">
            <StepResultContent agent={event.agent} result={event.result} />
          </div>
        </div>
      )}
    </div>
  );
}

// ─── Main page ────────────────────────────────────────────────────────────────

type Tab = "pipeline" | "papers" | "venues";

function ResearchPageInner() {
  const searchParams = useSearchParams();
  const router = useRouter();
  const topic = searchParams.get("topic") || "";
  const existingSession = searchParams.get("session") || "";

  const [agentEvents, setAgentEvents] = useState<AgentEvent[]>([]);
  const [papers, setPapers] = useState<Record<string, unknown>[]>([]);
  const [ideas, setIdeas] = useState<Record<string, unknown>[]>([]);
  const [venues, setVenues] = useState<Record<string, unknown>>({});
  const [sessionId, setSessionId] = useState("");
  const [isResearching, setIsResearching] = useState(false);
  const [pipelineDone, setPipelineDone] = useState(false);
  const [error, setError] = useState("");
  const [uploadingPdf, setUploadingPdf] = useState(false);
  const [activeTab, setActiveTab] = useState<Tab>("pipeline");
  const fileRef = useRef<HTMLInputElement>(null);
  const startTimes = useRef<Record<string, number>>({});
  const eventCounter = useRef(0);

  const handleSSEEvent = useCallback((evt: SSEEvent) => {
    const data = evt.data as Record<string, unknown>;

    if (evt.event === "agent_start") {
      const agent = data.agent as string;
      const now = Date.now();
      startTimes.current[`${agent}-${eventCounter.current + 1}`] = now;
      setAgentEvents((prev) => [
        ...prev,
        {
          id: `${agent}-${++eventCounter.current}`,
          agent,
          status: "running",
          message: (data.message as string) || `${agent} started`,
          timestamp: new Date(),
          startedAt: now,
        },
      ]);
    }

    if (evt.event === "agent_done") {
      const agent = data.agent as string;
      const result = data.result as Record<string, unknown>;
      const now = Date.now();
      setAgentEvents((prev) =>
        prev.map((e) => {
          if (e.agent === agent && e.status === "running") {
            return { ...e, status: "done", result, durationMs: now - e.startedAt };
          }
          return e;
        })
      );
      if (agent === "VenueRecommender" && result) setVenues(result);
      if (agent === "IdeaGenerator" && Array.isArray(result?.ideas)) {
        setIdeas(result.ideas as Record<string, unknown>[]);
      }
    }

    if (evt.event === "error") {
      const agent = (data.agent as string) || "System";
      setAgentEvents((prev) =>
        prev.map((e) =>
          e.agent === agent && e.status === "running"
            ? { ...e, status: "error", message: (data.message as string) || "Error" }
            : e
        )
      );
      setError((data.message as string) || "An error occurred");
    }

    if (evt.event === "pipeline_complete") {
      const sid = data.session_id as string;
      if (sid) {
        setSessionId(sid);
        // Fetch papers after pipeline complete
        fetch(`${API_BASE}/api/research/${sid}/papers`)
          .then((r) => r.json())
          .then((d) => { if (Array.isArray(d.papers)) setPapers(d.papers); })
          .catch(() => {});
      }
      if (data.state === "AWAITING_USER_SELECTION") {
        setPipelineDone(true);
        setIsResearching(false);
      }
    }
  }, []);

  // Restore existing session
  useEffect(() => {
    if (!existingSession) return;
    fetch(`${API_BASE}/api/research/${existingSession}`)
      .then((r) => r.json())
      .then((data) => {
        setSessionId(data.id);
        if (Array.isArray(data.ideas)) setIdeas(data.ideas);
        if (data.venues && Object.keys(data.venues).length) setVenues(data.venues);
        if (data.state === "AWAITING_USER_SELECTION" || data.state === "DONE") {
          setPipelineDone(true);
          // Synthesize fake done events for visual completeness
          const steps = ["TopicAnalyst","LiteratureSearch","BestPractices","VenueRecommender","SynthesisAgent","IdeaGenerator"];
          const fakeEvents: AgentEvent[] = steps.map((agent, i) => ({
            id: `${agent}-restored-${i}`,
            agent,
            status: "done",
            message: "Restored from saved session",
            timestamp: new Date(),
            startedAt: Date.now(),
            result: agent === "VenueRecommender" ? (data.venues || {}) :
                    agent === "IdeaGenerator" ? { ideas: data.ideas || [] } : {},
          }));
          setAgentEvents(fakeEvents);
        }
      })
      .then(() => {
        return fetch(`${API_BASE}/api/research/${existingSession}/papers`);
      })
      .then((r) => r.json())
      .then((d) => { if (Array.isArray(d.papers)) setPapers(d.papers); })
      .catch(() => setError("Could not restore session"));
  }, [existingSession]);

  useEffect(() => {
    if (!topic || existingSession) return;
    setIsResearching(true);
    streamResearch(topic, handleSSEEvent,
      (sid) => { if (sid) setSessionId(sid); setIsResearching(false); },
      (err) => { setError(err); setIsResearching(false); }
    );
  }, [topic, existingSession, handleSSEEvent]);

  const handleIdeaSelect = useCallback(
    async (ideaId: number, notes: string) => {
      if (!sessionId) return;
      router.push(`/paper?session=${sessionId}&idea=${ideaId}&notes=${encodeURIComponent(notes)}`);
    },
    [sessionId, router]
  );

  const handleUpload = useCallback(
    async (e: React.ChangeEvent<HTMLInputElement>) => {
      const file = e.target.files?.[0];
      if (!file || !sessionId) return;
      setUploadingPdf(true);
      try {
        await uploadPaper(sessionId, file);
        setPapers((prev) => [...prev, { title: file.name, source: "user_upload", authors: [], year: "", url: "" }]);
      } finally { setUploadingPdf(false); }
    },
    [sessionId]
  );

  const doneCount = agentEvents.filter((e) => e.status === "done").length;
  const totalSteps = 6;
  const progress = Math.round((doneCount / totalSteps) * 100);

  const tabs: { key: Tab; label: string; count?: number }[] = [
    { key: "pipeline", label: "Pipeline Steps" },
    { key: "papers", label: "Papers", count: papers.length },
    { key: "venues", label: "Venues" },
  ];

  return (
    <div className="min-h-screen bg-gray-50">
      {/* ── Top header ───────────────────────────────────────────────────── */}
      <div className="bg-white border-b border-gray-200 sticky top-0 z-20 shadow-sm">
        <div className="max-w-5xl mx-auto px-6 py-4">
          <div className="flex items-start justify-between gap-4">
            <div className="min-w-0">
              <div className="flex items-center gap-2 mb-1">
                <a href="/" className="text-xs text-blue-600 hover:underline flex-shrink-0">← Home</a>
                <span className="text-gray-300 text-xs">/</span>
                <span className="text-xs text-gray-500">Research Pipeline</span>
              </div>
              <h1 className="text-xl font-bold text-gray-900 truncate">{topic || "Research Pipeline"}</h1>
            </div>
            <div className="flex items-center gap-2 flex-shrink-0">
              {isResearching && (
                <span className="inline-flex items-center gap-1.5 text-xs font-semibold bg-blue-600 text-white rounded-full px-3 py-1.5">
                  <span className="w-2 h-2 rounded-full bg-white animate-pulse" />
                  Running
                </span>
              )}
              {pipelineDone && (
                <span className="inline-flex items-center gap-1.5 text-xs font-semibold bg-emerald-600 text-white rounded-full px-3 py-1.5">
                  ✓ Research Complete
                </span>
              )}
            </div>
          </div>
          {/* Progress */}
          {(isResearching || pipelineDone) && (
            <div className="mt-3">
              <div className="flex items-center justify-between text-xs text-gray-400 mb-1.5">
                <span>{doneCount} of {totalSteps} steps complete</span>
                <span>{progress}%</span>
              </div>
              <div className="w-full h-1.5 bg-gray-100 rounded-full overflow-hidden">
                <div className="h-full bg-blue-500 rounded-full transition-all duration-500" style={{ width: `${progress}%` }} />
              </div>
            </div>
          )}
        </div>

        {/* Tab bar */}
        <div className="max-w-5xl mx-auto px-6 border-t border-gray-100">
          <div className="flex gap-0">
            {tabs.map((t) => (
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
                {t.count != null && t.count > 0 && (
                  <span className="ml-1.5 bg-blue-100 text-blue-700 text-xs font-semibold px-1.5 py-0.5 rounded-full">{t.count}</span>
                )}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* ── Main content ─────────────────────────────────────────────────── */}
      <div className="max-w-5xl mx-auto px-6 py-8">
        {error && (
          <div className="bg-red-50 border border-red-200 text-red-800 rounded-xl p-4 text-sm mb-6">
            <strong>Error:</strong> {error}
          </div>
        )}

        {/* Pipeline tab */}
        {activeTab === "pipeline" && (
          <div className="space-y-4">
            {agentEvents.map((event, i) => (
              <StepCard
                key={event.id}
                event={event}
                isLatest={i === agentEvents.length - 1}
              />
            ))}

            {agentEvents.length === 0 && isResearching && (
              <div className="bg-white rounded-2xl border border-gray-200 py-24 text-center shadow-sm">
                <div className="w-16 h-16 rounded-full bg-blue-100 flex items-center justify-center mx-auto mb-4">
                  <svg className="animate-spin w-8 h-8 text-blue-500" viewBox="0 0 24 24" fill="none">
                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"/>
                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8z"/>
                  </svg>
                </div>
                <p className="text-lg font-semibold text-gray-700">Starting research pipeline…</p>
                <p className="text-sm text-gray-400 mt-2">Analyzing your topic</p>
              </div>
            )}

            {/* Ideas section — shown after pipeline completes */}
            {pipelineDone && ideas.length > 0 && (
              <div className="mt-8">
                <div className="flex items-center justify-between mb-4">
                  <div>
                    <h2 className="text-xl font-bold text-gray-900">Research Ideas</h2>
                    <p className="text-sm text-gray-500 mt-0.5">Select one to start writing your paper</p>
                  </div>
                  {sessionId && (
                    <div className="flex items-center gap-2">
                      <input ref={fileRef} type="file" accept=".pdf" onChange={handleUpload} className="hidden" />
                      <button
                        onClick={() => fileRef.current?.click()}
                        disabled={uploadingPdf}
                        className="text-xs font-medium px-3 py-1.5 rounded-lg border border-gray-300 text-gray-600 hover:bg-gray-50"
                      >
                        {uploadingPdf ? "Uploading…" : "Upload PDF"}
                      </button>
                    </div>
                  )}
                </div>
                <IdeaSelector
                  // eslint-disable-next-line @typescript-eslint/no-explicit-any
                  ideas={ideas as any}
                  onSelect={handleIdeaSelect}
                  isLoading={false}
                />
              </div>
            )}

            {pipelineDone && ideas.length === 0 && (
              <div className="bg-white rounded-2xl border border-gray-200 py-16 text-center">
                <p className="text-gray-500">No ideas generated yet.</p>
              </div>
            )}
          </div>
        )}

        {/* Papers tab */}
        {activeTab === "papers" && (
          <div>
            {papers.length > 0 ? (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {/* eslint-disable-next-line @typescript-eslint/no-explicit-any */}
                {(papers as any[]).map((p, i) => (
                  <PaperCard key={i} paper={p} />
                ))}
              </div>
            ) : (
              <div className="bg-white rounded-2xl border border-gray-200 py-24 text-center">
                <p className="text-4xl mb-4">📚</p>
                <p className="text-gray-500">
                  {isResearching ? "Searching for papers…" : "No papers found."}
                </p>
              </div>
            )}
          </div>
        )}

        {/* Venues tab */}
        {activeTab === "venues" && (
          <div className="bg-white rounded-2xl border border-gray-200 p-6">
            {Object.keys(venues).length > 0 ? (
              // eslint-disable-next-line @typescript-eslint/no-explicit-any
              <VenueTable venues={venues as any} />
            ) : (
              <div className="py-16 text-center">
                <p className="text-4xl mb-4">🏛️</p>
                <p className="text-gray-500">
                  {isResearching ? "Finding publication venues…" : "No venues found."}
                </p>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}

export default function ResearchPage() {
  return (
    <Suspense fallback={<div className="p-8 text-center text-gray-400 text-sm">Loading…</div>}>
      <ResearchPageInner />
    </Suspense>
  );
}
