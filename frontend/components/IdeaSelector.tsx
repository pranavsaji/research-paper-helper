"use client";

import { useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Textarea } from "@/components/ui/textarea";

interface Idea {
  id: number;
  title: string;
  research_question: string;
  hypothesis: string;
  novelty_score: number;
  novelty_explanation: string;
  methodology_sketch: string;
  expected_contribution: string;
  feasibility: "high" | "medium" | "low";
  estimated_timeline: string;
  target_venue_type: string;
  risks: string[];
}

interface IdeaSelectorProps {
  ideas: Idea[];
  onSelect: (ideaId: number, notes: string) => void;
  isLoading?: boolean;
}

const FEASIBILITY_COLOR: Record<string, string> = {
  high: "bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200",
  medium: "bg-yellow-100 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-200",
  low: "bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200",
};

function NoveltyBar({ score }: { score: number }) {
  const pct = Math.round(score * 100);
  const color = pct >= 70 ? "bg-green-500" : pct >= 50 ? "bg-yellow-500" : "bg-red-400";
  return (
    <div className="flex items-center gap-2">
      <div className="flex-1 bg-muted rounded-full h-2">
        <div className={`h-2 rounded-full ${color} transition-all`} style={{ width: `${pct}%` }} />
      </div>
      <span className="text-xs font-mono font-bold">{pct}%</span>
    </div>
  );
}

export function IdeaSelector({ ideas, onSelect, isLoading }: IdeaSelectorProps) {
  const [selected, setSelected] = useState<number | null>(null);
  const [notes, setNotes] = useState("");
  const [expanded, setExpanded] = useState<number | null>(null);

  return (
    <div className="space-y-4">
      <p className="text-sm text-muted-foreground">
        Select one research direction to develop into a full paper.
      </p>
      {ideas.map((idea) => (
        <Card
          key={idea.id}
          className={`cursor-pointer transition-all border-2 ${
            selected === idea.id
              ? "border-primary bg-primary/5"
              : "border-transparent hover:border-muted-foreground/30"
          }`}
          onClick={() => setSelected(idea.id)}
        >
          <CardHeader className="pb-2">
            <div className="flex items-start justify-between gap-2">
              <div className="flex items-start gap-2">
                <input
                  type="radio"
                  checked={selected === idea.id}
                  onChange={() => setSelected(idea.id)}
                  className="mt-1 flex-shrink-0"
                />
                <CardTitle className="text-sm font-semibold leading-tight">
                  {idea.title}
                </CardTitle>
              </div>
              <div className="flex gap-1 flex-shrink-0">
                <span
                  className={`text-xs px-1.5 py-0.5 rounded font-medium ${
                    FEASIBILITY_COLOR[idea.feasibility]
                  }`}
                >
                  {idea.feasibility}
                </span>
                <Badge variant="outline" className="text-xs">
                  {idea.target_venue_type}
                </Badge>
              </div>
            </div>
            <div className="ml-5">
              <p className="text-xs text-muted-foreground mb-2">{idea.research_question}</p>
              <div className="space-y-1">
                <p className="text-xs font-medium text-muted-foreground">Novelty Score</p>
                <NoveltyBar score={idea.novelty_score} />
                <p className="text-xs text-muted-foreground">{idea.novelty_explanation}</p>
              </div>
            </div>
          </CardHeader>
          {expanded === idea.id && (
            <CardContent className="pt-0 ml-5 space-y-2 text-xs">
              <div>
                <p className="font-medium">Hypothesis</p>
                <p className="text-muted-foreground">{idea.hypothesis}</p>
              </div>
              <div>
                <p className="font-medium">Methodology</p>
                <p className="text-muted-foreground">{idea.methodology_sketch}</p>
              </div>
              <div>
                <p className="font-medium">Expected Contribution</p>
                <p className="text-muted-foreground">{idea.expected_contribution}</p>
              </div>
              <div>
                <p className="font-medium">Timeline: {idea.estimated_timeline}</p>
              </div>
              {idea.risks.length > 0 && (
                <div>
                  <p className="font-medium">Risks</p>
                  <ul className="list-disc list-inside text-muted-foreground">
                    {idea.risks.map((r, i) => <li key={i}>{r}</li>)}
                  </ul>
                </div>
              )}
            </CardContent>
          )}
          <div className="px-4 pb-3 ml-5">
            <button
              onClick={(e) => {
                e.stopPropagation();
                setExpanded(expanded === idea.id ? null : idea.id);
              }}
              className="text-xs text-primary hover:underline"
            >
              {expanded === idea.id ? "Show less ↑" : "Show details ↓"}
            </button>
          </div>
        </Card>
      ))}

      {selected !== null && (
        <div className="space-y-2 mt-4">
          <label className="text-sm font-medium">Additional Notes (optional)</label>
          <Textarea
            placeholder="Add any specific requirements, constraints, or directions you want the paper to follow..."
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            rows={3}
          />
          <Button
            className="w-full"
            onClick={() => onSelect(selected, notes)}
            disabled={isLoading}
          >
            {isLoading ? "Writing paper..." : "Generate Paper →"}
          </Button>
        </div>
      )}
    </div>
  );
}
