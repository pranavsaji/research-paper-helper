"use client";

import { ScrollArea } from "@/components/ui/scroll-area";

interface AgentEvent {
  id: string;
  agent: string;
  status: "running" | "done" | "error";
  message: string;
  timestamp: Date;
  result?: Record<string, unknown>;
}

interface AgentTimelineProps {
  events: AgentEvent[];
}

const AGENT_ICONS: Record<string, string> = {
  TopicAnalyst: "🔍",
  LiteratureSearch: "📚",
  BestPractices: "📋",
  VenueRecommender: "🏛️",
  SynthesisAgent: "🧠",
  IdeaGenerator: "💡",
  OutlineAgent: "📝",
  WritingAgent: "✍️",
  ReviewAgent: "🔬",
  FeedbackProcessor: "🔄",
  Formatter: "📄",
};

const AGENT_LABELS: Record<string, string> = {
  TopicAnalyst: "Topic Analysis",
  LiteratureSearch: "Literature Search",
  BestPractices: "Best Practices",
  VenueRecommender: "Venue Finder",
  SynthesisAgent: "Synthesis",
  IdeaGenerator: "Idea Generator",
  OutlineAgent: "Outline",
  WritingAgent: "Writing",
  ReviewAgent: "Review",
  FeedbackProcessor: "Feedback",
  Formatter: "Export",
};

function resultSummary(result: Record<string, unknown>): string {
  const parts: string[] = [];
  if (result.paper_count) parts.push(`${result.paper_count} papers`);
  if (result.gaps_found) parts.push(`${result.gaps_found} gaps`);
  if (Array.isArray(result.ideas)) parts.push(`${result.ideas.length} ideas`);
  if (result.quality_score) parts.push(`Q: ${result.quality_score}/10`);
  if (result.output_dir) parts.push("saved");
  return parts.join(" · ");
}

export function AgentTimeline({ events }: AgentTimelineProps) {
  return (
    <ScrollArea className="h-80">
      <div className="space-y-1.5 pr-2">
        {events.map((event) => (
          <div
            key={event.id}
            className={`flex items-start gap-2.5 px-3 py-2.5 rounded-xl transition-all ${
              event.status === "running"
                ? "bg-blue-50 border border-blue-200"
                : event.status === "error"
                ? "bg-red-50 border border-red-200"
                : "bg-emerald-50 border border-emerald-200"
            }`}
          >
            {/* Status dot */}
            <div className="flex-shrink-0 mt-0.5">
              {event.status === "running" ? (
                <span className="flex h-5 w-5 items-center justify-center rounded-full bg-blue-500">
                  <span className="h-2 w-2 rounded-full bg-white animate-pulse" />
                </span>
              ) : event.status === "error" ? (
                <span className="flex h-5 w-5 items-center justify-center rounded-full bg-red-500 text-white text-[10px] font-bold">✕</span>
              ) : (
                <span className="flex h-5 w-5 items-center justify-center rounded-full bg-emerald-500 text-white text-[10px] font-bold">✓</span>
              )}
            </div>

            <div className="flex-1 min-w-0">
              <div className="flex items-center justify-between gap-1">
                <span className="text-xs font-semibold text-gray-800">
                  {AGENT_ICONS[event.agent] || "🤖"} {AGENT_LABELS[event.agent] || event.agent}
                </span>
                <span className="text-[10px] text-gray-400 flex-shrink-0">
                  {event.timestamp.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}
                </span>
              </div>
              <p className="text-[11px] text-gray-500 truncate mt-0.5 leading-tight">{event.message}</p>
              {event.status === "done" && event.result && resultSummary(event.result) && (
                <p className="text-[11px] font-medium text-emerald-700 mt-0.5">{resultSummary(event.result)}</p>
              )}
            </div>
          </div>
        ))}
        {events.length === 0 && (
          <div className="text-center py-10">
            <p className="text-sm text-gray-400">Agents will appear here as they run.</p>
          </div>
        )}
      </div>
    </ScrollArea>
  );
}
