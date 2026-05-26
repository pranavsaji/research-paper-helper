"use client";

import { useState, useCallback, useEffect } from "react";
import { useRouter } from "next/navigation";
import { API_BASE } from "@/lib/api";

const EXAMPLE_TOPICS = [
  "Transformer attention mechanisms for long-context understanding",
  "CRISPR gene editing in clinical oncology trials",
  "Cognitive biases in human-AI decision making",
  "Federated learning for privacy-preserving healthcare AI",
  "Quantum error correction in near-term quantum computers",
];

const FEATURES = [
  {
    icon: "🔍",
    title: "Live Literature Search",
    desc: "Simultaneously queries arXiv, Semantic Scholar, PubMed, and CrossRef — up to 60 ranked papers in seconds.",
    color: "bg-blue-50 border-blue-100",
    iconBg: "bg-blue-100",
  },
  {
    icon: "🧠",
    title: "Deep Synthesis",
    desc: "Claude Opus reads all papers, maps key themes, contributions, and surfaces research gaps you can act on.",
    color: "bg-indigo-50 border-indigo-100",
    iconBg: "bg-indigo-100",
  },
  {
    icon: "💡",
    title: "Novelty Scoring",
    desc: "Generates 5 original research ideas, each scored 0–100% for novelty against the full ingested corpus.",
    color: "bg-sky-50 border-sky-100",
    iconBg: "bg-sky-100",
  },
  {
    icon: "✍️",
    title: "Streaming Paper Generation",
    desc: "Writes section-by-section with RAG-grounded citations, streaming each word live to your screen.",
    color: "bg-blue-50 border-blue-100",
    iconBg: "bg-blue-100",
  },
  {
    icon: "🔬",
    title: "Internal Peer Review",
    desc: "A dedicated ReviewAgent critiques every section and triggers rewrites for any critical issues.",
    color: "bg-indigo-50 border-indigo-100",
    iconBg: "bg-indigo-100",
  },
  {
    icon: "📄",
    title: "Format-Perfect Export",
    desc: "IEEE, NeurIPS, ACM, IMRAD, APA templates. Exports LaTeX + compiled PDF + BibTeX in one click.",
    color: "bg-sky-50 border-sky-100",
    iconBg: "bg-sky-100",
  },
];

const FORMATS = ["IEEE", "NeurIPS", "ACM", "IMRAD", "APA", "APS"];

const STEPS = [
  { n: "01", label: "Enter topic", desc: "Any academic field" },
  { n: "02", label: "Search & synthesize", desc: "60+ papers analysed" },
  { n: "03", label: "Pick an idea", desc: "5 novel directions" },
  { n: "04", label: "Download paper", desc: "LaTeX + PDF ready" },
];

interface SessionSummary {
  id: string;
  topic: string;
  state: string;
  created_at: string;
  updated_at: string;
  paper_title: string | null;
  paper_count: number;
  idea_count: number;
  selected_idea_id: number | null;
  output_dir: string | null;
}

function timeAgo(iso: string): string {
  const diff = Math.floor((Date.now() - new Date(iso).getTime()) / 1000);
  if (diff < 60) return "just now";
  if (diff < 3600) return `${Math.floor(diff / 60)}m ago`;
  if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`;
  return `${Math.floor(diff / 86400)}d ago`;
}

export default function HomePage() {
  const [topic, setTopic] = useState("");
  const [loading, setLoading] = useState(false);
  const [sessions, setSessions] = useState<SessionSummary[]>([]);
  const router = useRouter();

  useEffect(() => {
    fetch(`${API_BASE}/api/sessions`)
      .then((r) => r.json())
      .then((d) => setSessions(d.sessions || []))
      .catch(() => {});
  }, []);

  const handleStart = useCallback(() => {
    const trimmed = topic.trim();
    if (!trimmed) return;
    setLoading(true);
    router.push(`/research?topic=${encodeURIComponent(trimmed)}`);
  }, [topic, router]);

  const handleResumeSession = useCallback((s: SessionSummary) => {
    if (s.state === "DONE") {
      router.push(`/paper?session=${s.id}`);
    } else {
      router.push(`/research?session=${s.id}&topic=${encodeURIComponent(s.topic)}`);
    }
  }, [router]);

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 via-blue-50 to-indigo-50">

      {/* ── HERO ─────────────────────────────────────────────────────────── */}
      <section className="relative overflow-hidden">
        {/* blue gradient backdrop */}
        <div className="absolute inset-0 hero-gradient opacity-95" />
        {/* subtle grid pattern */}
        <div
          className="absolute inset-0 opacity-10"
          style={{
            backgroundImage:
              "radial-gradient(circle at 1px 1px, rgba(255,255,255,0.4) 1px, transparent 0)",
            backgroundSize: "32px 32px",
          }}
        />

        <div className="relative max-w-7xl mx-auto px-6 py-20 flex flex-col items-center text-center">
          {/* pill badge */}
          <div className="inline-flex items-center gap-2 bg-white/20 border border-white/30 text-white text-sm font-medium rounded-full px-4 py-1.5 mb-6 backdrop-blur-sm">
            <span className="w-2 h-2 rounded-full bg-green-300 animate-pulse" />
            10 AI Agents · Claude Opus 4 · Real-time streaming
          </div>

          <h1 className="text-5xl sm:text-6xl font-extrabold text-white leading-tight max-w-4xl mb-5 tracking-tight">
            Research Paper,<br />
            <span className="text-blue-200">From Idea to Submission</span>
          </h1>

          <p className="text-blue-100 text-lg sm:text-xl max-w-2xl mb-10 leading-relaxed">
            Enter a topic. A team of specialized AI agents searches the literature,
            identifies gaps, proposes novel ideas, and writes a publication-ready
            paper in your field&apos;s exact format.
          </p>

          {/* Search box */}
          <div className="w-full max-w-2xl">
            <div className="flex gap-2 bg-white rounded-2xl shadow-2xl p-2">
              <input
                value={topic}
                onChange={(e) => setTopic(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && handleStart()}
                placeholder="e.g. Attention mechanisms in transformers for long documents…"
                className="flex-1 px-4 py-3 text-base text-gray-800 bg-transparent outline-none placeholder:text-gray-400"
                autoFocus
              />
              <button
                onClick={handleStart}
                disabled={!topic.trim() || loading}
                className="flex-shrink-0 px-6 py-3 rounded-xl text-white font-semibold text-base transition-all disabled:opacity-50 disabled:cursor-not-allowed"
                style={{ background: loading ? "#93c5fd" : "linear-gradient(135deg,#1d4ed8,#3b82f6)" }}
              >
                {loading ? (
                  <span className="flex items-center gap-2">
                    <svg className="animate-spin w-4 h-4" viewBox="0 0 24 24" fill="none">
                      <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"/>
                      <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8z"/>
                    </svg>
                    Starting…
                  </span>
                ) : "Research →"}
              </button>
            </div>

            {/* Example chips */}
            <div className="flex flex-wrap gap-2 justify-center mt-4">
              {EXAMPLE_TOPICS.map((t) => (
                <button
                  key={t}
                  onClick={() => setTopic(t)}
                  className="text-xs bg-white/20 hover:bg-white/30 border border-white/30 text-white rounded-full px-3 py-1.5 transition-colors backdrop-blur-sm"
                >
                  {t}
                </button>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* ── HOW IT WORKS ─────────────────────────────────────────────────── */}
      <section className="max-w-7xl mx-auto px-6 py-16">
        <h2 className="text-2xl font-bold text-center text-gray-800 mb-10">How it works</h2>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          {STEPS.map((s, i) => (
            <div key={s.n} className="relative flex flex-col items-center text-center">
              {i < STEPS.length - 1 && (
                <div className="hidden md:block absolute top-6 left-[calc(50%+28px)] right-0 h-px bg-blue-200" />
              )}
              <div className="w-12 h-12 rounded-full hero-gradient flex items-center justify-center text-white font-bold text-sm shadow-lg mb-3 z-10">
                {s.n}
              </div>
              <p className="font-semibold text-gray-800 text-sm">{s.label}</p>
              <p className="text-xs text-gray-500 mt-0.5">{s.desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* ── FEATURES ─────────────────────────────────────────────────────── */}
      <section className="max-w-7xl mx-auto px-6 pb-16">
        <h2 className="text-2xl font-bold text-center text-gray-800 mb-10">Everything you need</h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-5">
          {FEATURES.map((f) => (
            <div
              key={f.title}
              className={`rounded-2xl border p-6 ${f.color} hover:shadow-md transition-shadow`}
            >
              <div className={`w-10 h-10 rounded-xl ${f.iconBg} flex items-center justify-center text-xl mb-4`}>
                {f.icon}
              </div>
              <h3 className="font-semibold text-gray-900 mb-2">{f.title}</h3>
              <p className="text-sm text-gray-600 leading-relaxed">{f.desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* ── RECENT SEARCHES ──────────────────────────────────────────────── */}
      {sessions.length > 0 && (
        <section className="max-w-7xl mx-auto px-6 pb-16">
          <h2 className="text-2xl font-bold text-gray-800 mb-6">Recent Searches</h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
            {sessions.map((s) => (
              <button
                key={s.id}
                onClick={() => handleResumeSession(s)}
                className="text-left rounded-2xl border border-blue-100 bg-white hover:shadow-md hover:border-blue-300 transition-all p-5 group"
              >
                <div className="flex items-start justify-between gap-2 mb-2">
                  <p className="font-semibold text-gray-900 text-sm leading-snug line-clamp-2 group-hover:text-blue-700 transition-colors">
                    {s.paper_title || s.topic}
                  </p>
                  <span className={`flex-shrink-0 text-xs font-semibold rounded-full px-2.5 py-0.5 ${
                    s.state === "DONE"
                      ? "bg-green-50 text-green-700 border border-green-200"
                      : s.state === "AWAITING_USER_SELECTION"
                      ? "bg-blue-50 text-blue-700 border border-blue-200"
                      : "bg-gray-50 text-gray-500 border border-gray-200"
                  }`}>
                    {s.state === "DONE" ? "Complete" : s.state === "AWAITING_USER_SELECTION" ? "Awaiting" : s.state}
                  </span>
                </div>
                {s.paper_title && (
                  <p className="text-xs text-gray-500 mb-2 line-clamp-1">{s.topic}</p>
                )}
                <div className="flex items-center gap-3 text-xs text-gray-400">
                  {s.paper_count > 0 && <span>{s.paper_count} papers</span>}
                  {s.idea_count > 0 && <span>{s.idea_count} ideas</span>}
                  <span className="ml-auto">{timeAgo(s.updated_at || s.created_at)}</span>
                </div>
              </button>
            ))}
          </div>
        </section>
      )}

      {/* ── FORMATS FOOTER ───────────────────────────────────────────────── */}
      <section className="border-t border-blue-100 bg-white">
        <div className="max-w-7xl mx-auto px-6 py-8 flex flex-col sm:flex-row items-center justify-between gap-4">
          <p className="text-sm font-medium text-gray-500">Supported publication formats</p>
          <div className="flex flex-wrap gap-2">
            {FORMATS.map((f) => (
              <span
                key={f}
                className="text-xs font-semibold border border-blue-200 text-blue-700 bg-blue-50 rounded-full px-3 py-1"
              >
                {f}
              </span>
            ))}
          </div>
        </div>
      </section>
    </div>
  );
}
