"use client";

import { Badge } from "@/components/ui/badge";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";

interface Journal {
  name: string;
  abbreviation: string;
  impact_factor: string;
  acceptance_rate: string;
  scope_match: "high" | "medium" | "low";
  open_access: boolean;
  typical_review_time: string;
  why_suitable: string;
}

interface Conference {
  name: string;
  abbreviation: string;
  tier: string;
  acceptance_rate: string;
  scope_match: "high" | "medium" | "low";
  typical_deadline: string;
  why_suitable: string;
}

interface VenueData {
  journals?: Journal[];
  conferences?: Conference[];
  recommendation_rationale?: string;
  predatory_warning?: string;
}

const MATCH_COLOR: Record<string, string> = {
  high: "bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200",
  medium: "bg-yellow-100 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-200",
  low: "bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200",
};

export function VenueTable({ venues }: { venues: VenueData }) {
  const journals = venues?.journals || [];
  const conferences = venues?.conferences || [];

  return (
    <div className="space-y-3">
      {venues.recommendation_rationale && (
        <p className="text-xs text-muted-foreground bg-muted rounded p-2">
          💡 {venues.recommendation_rationale}
        </p>
      )}

      <Tabs defaultValue="journals">
        <TabsList className="w-full">
          <TabsTrigger value="journals" className="flex-1">
            Journals ({journals.length})
          </TabsTrigger>
          <TabsTrigger value="conferences" className="flex-1">
            Conferences ({conferences.length})
          </TabsTrigger>
        </TabsList>

        <TabsContent value="journals">
          <div className="space-y-2">
            {journals.map((j, i) => (
              <div key={i} className="border rounded p-3 text-xs space-y-1">
                <div className="flex items-center justify-between">
                  <div>
                    <span className="font-semibold">{j.abbreviation}</span>
                    <span className="text-muted-foreground ml-1 text-xs">— {j.name}</span>
                  </div>
                  <div className="flex gap-1">
                    <span className={`px-1.5 py-0.5 rounded font-medium ${MATCH_COLOR[j.scope_match]}`}>
                      {j.scope_match} fit
                    </span>
                    {j.open_access && (
                      <Badge variant="outline" className="text-xs">OA</Badge>
                    )}
                  </div>
                </div>
                <div className="flex gap-3 text-muted-foreground">
                  <span>IF: {j.impact_factor}</span>
                  <span>Accept: {j.acceptance_rate}</span>
                  <span>Review: {j.typical_review_time}</span>
                </div>
                <p className="text-muted-foreground">{j.why_suitable}</p>
              </div>
            ))}
          </div>
        </TabsContent>

        <TabsContent value="conferences">
          <div className="space-y-2">
            {conferences.map((c, i) => (
              <div key={i} className="border rounded p-3 text-xs space-y-1">
                <div className="flex items-center justify-between">
                  <div>
                    <span className="font-semibold">{c.abbreviation}</span>
                    <span className="text-muted-foreground ml-1 text-xs">— {c.name}</span>
                  </div>
                  <div className="flex gap-1">
                    <Badge variant="outline" className="text-xs">{c.tier}</Badge>
                    <span className={`px-1.5 py-0.5 rounded font-medium ${MATCH_COLOR[c.scope_match]}`}>
                      {c.scope_match} fit
                    </span>
                  </div>
                </div>
                <div className="flex gap-3 text-muted-foreground">
                  <span>Accept: {c.acceptance_rate}</span>
                  <span>Deadline: {c.typical_deadline}</span>
                </div>
                <p className="text-muted-foreground">{c.why_suitable}</p>
              </div>
            ))}
          </div>
        </TabsContent>
      </Tabs>

      {venues.predatory_warning && (
        <div className="text-xs text-red-700 bg-red-50 dark:bg-red-950 dark:text-red-300 rounded p-2">
          ⚠️ {venues.predatory_warning}
        </div>
      )}
    </div>
  );
}
