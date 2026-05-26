"use client";

import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

interface Paper {
  title: string;
  authors: string[];
  year: string;
  abstract?: string;
  snippet?: string;
  url: string;
  source: string;
  venue?: string;
  citation_count?: number;
  similarity?: number;
}

interface PaperCardProps {
  paper: Paper;
}

const SOURCE_COLORS: Record<string, string> = {
  arxiv: "bg-orange-100 text-orange-800 dark:bg-orange-900 dark:text-orange-200",
  semantic_scholar: "bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-200",
  pubmed: "bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200",
  crossref: "bg-purple-100 text-purple-800 dark:bg-purple-900 dark:text-purple-200",
  user_upload: "bg-yellow-100 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-200",
};

export function PaperCard({ paper }: PaperCardProps) {
  const displayText = paper.snippet || paper.abstract || "";

  return (
    <Card className="hover:shadow-md transition-shadow">
      <CardHeader className="pb-2">
        <div className="flex items-start justify-between gap-2">
          <CardTitle className="text-sm font-semibold leading-tight line-clamp-2">
            {paper.title}
          </CardTitle>
          {paper.similarity !== undefined && (
            <span className="text-xs bg-primary/10 text-primary rounded px-1.5 py-0.5 flex-shrink-0 font-mono">
              {Math.round(paper.similarity * 100)}%
            </span>
          )}
        </div>
        <div className="flex flex-wrap gap-1 mt-1">
          <span
            className={`text-xs px-1.5 py-0.5 rounded font-medium ${
              SOURCE_COLORS[paper.source] || "bg-gray-100 text-gray-700"
            }`}
          >
            {paper.source.replace("_", " ")}
          </span>
          {paper.year && (
            <Badge variant="outline" className="text-xs">
              {paper.year}
            </Badge>
          )}
          {paper.citation_count !== undefined && paper.citation_count > 0 && (
            <Badge variant="outline" className="text-xs">
              {paper.citation_count} citations
            </Badge>
          )}
        </div>
      </CardHeader>
      <CardContent className="pt-0">
        {paper.authors.length > 0 && (
          <p className="text-xs text-muted-foreground mb-1 truncate">
            {paper.authors.slice(0, 3).join(", ")}
            {paper.authors.length > 3 && ` +${paper.authors.length - 3} more`}
          </p>
        )}
        {paper.venue && (
          <p className="text-xs text-muted-foreground mb-1 italic truncate">{paper.venue}</p>
        )}
        {displayText && (
          <p className="text-xs text-muted-foreground line-clamp-3 mt-1">{displayText}</p>
        )}
        {paper.url && (
          <a
            href={paper.url}
            target="_blank"
            rel="noopener noreferrer"
            className="text-xs text-primary hover:underline mt-2 block"
          >
            View paper →
          </a>
        )}
      </CardContent>
    </Card>
  );
}
