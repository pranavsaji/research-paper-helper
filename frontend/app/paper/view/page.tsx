"use client";

import { useEffect, useState, Suspense } from "react";
import { useSearchParams } from "next/navigation";
import { API_BASE } from "@/lib/api";

interface SessionData {
  topic: string;
  state: string;
  outline: {
    paper_title?: string;
    abstract_keywords?: string[];
    contributions_list?: string[];
    sections?: { name: string; order: number }[];
  };
  sections: Record<string, string>;
  topic_config: {
    format?: string;
    citation_style?: string;
    domain?: string;
  };
}

const FORMAT_LABELS: Record<string, string> = {
  ieee: "IEEE", neurips: "NeurIPS", acm: "ACM",
  imrad: "IMRAD", apa: "APA 7th", aps: "APS", mla: "MLA",
};

function toRoman(n: number): string {
  const vals: [number, string][] = [[10,"X"],[9,"IX"],[5,"V"],[4,"IV"],[1,"I"]];
  let r = "";
  for (const [v, s] of vals) { while (n >= v) { r += s; n -= v; } }
  return r;
}

function parseBibtex(bib: string): { key: string; title: string; authors: string; year: string; venue: string; url: string }[] {
  const entries: ReturnType<typeof parseBibtex> = [];
  const blocks = bib.split(/^@/m).filter(Boolean);
  for (const block of blocks) {
    const key = block.match(/\{([^,]+),/)?.[1]?.trim() ?? "";
    const get = (field: string) => block.match(new RegExp(`${field}\\s*=\\s*\\{([^}]*)\\}`, "i"))?.[1]?.trim() ?? "";
    entries.push({
      key,
      title: get("title"),
      authors: get("author"),
      year: get("year"),
      venue: get("journal") || get("booktitle") || "",
      url: get("url"),
    });
  }
  return entries.filter(e => e.title);
}

function PaperViewInner() {
  const searchParams = useSearchParams();
  const sessionId = searchParams.get("session") || "";
  const [data, setData] = useState<SessionData | null>(null);
  const [bibtex, setBibtex] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    if (!sessionId) return;
    Promise.all([
      fetch(`${API_BASE}/api/research/${sessionId}`).then(r => r.json()),
      fetch(`${API_BASE}/api/research/${sessionId}/references`).then(r => r.json()),
    ])
      .then(([session, refs]) => {
        setData(session);
        setBibtex(refs.bibtex || "");
      })
      .catch(() => setError("Could not load paper"));
  }, [sessionId]);

  if (error) return (
    <div className="min-h-screen flex items-center justify-center">
      <p className="text-red-500 text-sm">{error}</p>
    </div>
  );

  if (!data) return (
    <div className="min-h-screen flex items-center justify-center">
      <p className="text-gray-400 text-sm">Loading paper…</p>
    </div>
  );

  const title = data.outline?.paper_title || data.topic;
  const keywords = data.outline?.abstract_keywords || [];
  const contributions = data.outline?.contributions_list || [];
  const format = data.topic_config?.format || "ieee";
  const formatLabel = FORMAT_LABELS[format] || format.toUpperCase();
  const citationStyle = data.topic_config?.citation_style || "";

  const orderedSectionNames = data.outline?.sections
    ? data.outline.sections
        .filter(s => s.name !== "References")
        .sort((a, b) => a.order - b.order)
        .map(s => s.name)
    : Object.keys(data.sections);

  const abstract = data.sections["Abstract"] || "";
  const bodySections = orderedSectionNames.filter(n => n !== "Abstract" && data.sections[n]);
  const references = parseBibtex(bibtex);
  const useRoman = ["ieee", "acm", "neurips"].includes(format);

  return (
    <>
      {/* Print styles */}
      <style>{`
        @media print {
          .no-print { display: none !important; }
          body { font-size: 10pt; }
          .paper-page { box-shadow: none; margin: 0; max-width: 100%; }
        }
        @page { size: A4; margin: 20mm 18mm; }
      `}</style>

      {/* Toolbar */}
      <div className="no-print fixed top-0 inset-x-0 z-50 bg-white border-b border-gray-200 shadow-sm">
        <div className="max-w-5xl mx-auto px-6 py-2.5 flex items-center justify-between">
          <div className="flex items-center gap-4">
            <a href={`/paper?session=${sessionId}`} className="text-sm text-blue-600 hover:underline">
              Back to Editor
            </a>
            <span className="text-gray-300 text-xs">|</span>
            <span className="text-xs font-semibold bg-blue-100 text-blue-700 px-2.5 py-0.5 rounded-full">{formatLabel}</span>
            {citationStyle && <span className="text-xs text-gray-400">{citationStyle}</span>}
          </div>
          <div className="flex items-center gap-2">
            <button
              onClick={() => window.print()}
              className="text-xs font-medium px-3 py-1.5 rounded-lg border border-gray-300 text-gray-600 hover:bg-gray-50"
            >
              Print / Save PDF
            </button>
            <a
              href={`${API_BASE}/api/research/${sessionId}/download/latex`}
              download="paper.tex"
              className="text-xs font-medium px-3 py-1.5 rounded-lg border border-gray-300 text-gray-600 hover:bg-gray-50"
            >
              Download LaTeX
            </a>
            <a
              href={`${API_BASE}/api/research/${sessionId}/download/bibtex`}
              download="references.bib"
              className="text-xs font-medium px-3 py-1.5 rounded-lg border border-gray-300 text-gray-600 hover:bg-gray-50"
            >
              Download BibTeX
            </a>
            <a
              href={`${API_BASE}/api/research/${sessionId}/download/pdf`}
              download="paper.pdf"
              className="text-xs font-semibold px-4 py-1.5 rounded-lg bg-blue-600 text-white hover:bg-blue-700"
            >
              Download PDF
            </a>
          </div>
        </div>
      </div>

      {/* Paper document */}
      <div className="pt-14 pb-16 no-print:bg-gray-100 min-h-screen" style={{ backgroundColor: "#f3f4f6" }}>
        <div className="max-w-[800px] mx-auto my-6 bg-white shadow-md rounded-sm paper-page" style={{ fontFamily: "'Times New Roman', Times, serif" }}>
          <div className="px-16 py-14">

            {/* Title */}
            <h1 style={{ fontSize: "20px", fontWeight: "bold", textAlign: "center", lineHeight: 1.3, marginBottom: "10px" }}>
              {title}
            </h1>

            {/* Authors */}
            <p style={{ textAlign: "center", fontSize: "13px", color: "#555", marginBottom: "4px" }}>
              Author Name
            </p>
            <p style={{ textAlign: "center", fontSize: "12px", color: "#888", marginBottom: "24px" }}>
              Institution Name · author@institution.edu
            </p>

            <hr style={{ borderColor: "#ddd", marginBottom: "20px" }} />

            {/* Abstract */}
            {abstract && (
              <div style={{ marginBottom: "20px" }}>
                <p style={{ fontSize: "11px", fontWeight: "bold", textAlign: "center", textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: "10px", color: "#444" }}>
                  Abstract
                </p>
                <p style={{ fontSize: "13.5px", lineHeight: 1.7, textAlign: "justify", fontStyle: "italic", color: "#333", maxWidth: "640px", margin: "0 auto" }}>
                  {abstract}
                </p>
                {keywords.length > 0 && (
                  <p style={{ fontSize: "12px", textAlign: "center", marginTop: "12px", color: "#555" }}>
                    <strong>Keywords:</strong> {keywords.join(", ")}
                  </p>
                )}
              </div>
            )}

            <hr style={{ borderColor: "#ddd", marginBottom: "24px" }} />

            {/* Contributions */}
            {contributions.length > 0 && (
              <div style={{ marginBottom: "24px" }}>
                <p style={{ fontSize: "13.5px", fontWeight: "bold", marginBottom: "8px", color: "#111" }}>
                  The main contributions of this paper are:
                </p>
                <ol style={{ paddingLeft: "20px", margin: 0 }}>
                  {contributions.map((c, i) => (
                    <li key={i} style={{ fontSize: "13.5px", lineHeight: 1.8, color: "#222", marginBottom: "4px" }}>{c}</li>
                  ))}
                </ol>
              </div>
            )}

            {/* Body sections */}
            {bodySections.map((name, idx) => {
              const content = data.sections[name];
              const sectionNum = useRoman ? `${toRoman(idx + 1)}.` : `${idx + 1}.`;
              return (
                <div key={name} style={{ marginBottom: "24px" }}>
                  <h2 style={{ fontSize: "14px", fontWeight: "bold", textTransform: useRoman ? "uppercase" : "none", marginBottom: "10px", color: "#111" }}>
                    {sectionNum} {useRoman ? name.toUpperCase() : name}
                  </h2>
                  <div style={{ fontSize: "13.5px", lineHeight: 1.85, textAlign: "justify", color: "#222", whiteSpace: "pre-wrap" }}>
                    {content}
                  </div>
                </div>
              );
            })}

            {/* References */}
            <div style={{ marginTop: "32px", paddingTop: "20px", borderTop: "1px solid #ddd" }}>
              <h2 style={{ fontSize: "14px", fontWeight: "bold", textTransform: useRoman ? "uppercase" : "none", marginBottom: "14px", color: "#111" }}>
                {useRoman ? `${toRoman(bodySections.length + 1)}. ` : `${bodySections.length + 1}. `}
                {format === "mla" ? "WORKS CITED" : "REFERENCES"}
              </h2>
              {references.length > 0 ? (
                <ol style={{ paddingLeft: "0", margin: 0, listStyle: "none" }}>
                  {references.map((ref, i) => (
                    <li key={ref.key} style={{ fontSize: "12px", lineHeight: 1.6, color: "#333", marginBottom: "8px", paddingLeft: "28px", textIndent: "-28px" }}>
                      <span style={{ fontWeight: "bold" }}>[{i + 1}]</span>{" "}
                      {ref.authors && <>{ref.authors}. </>}
                      {ref.title && <>&ldquo;{ref.title}.&rdquo; </>}
                      {ref.venue && <em>{ref.venue}{ref.year ? `, ${ref.year}` : ""}. </em>}
                      {ref.url && (
                        <a href={ref.url} style={{ color: "#2563eb", wordBreak: "break-all" }}>{ref.url}</a>
                      )}
                    </li>
                  ))}
                </ol>
              ) : (
                <p style={{ fontSize: "12px", color: "#9ca3af", fontStyle: "italic" }}>
                  References available in the BibTeX file. Download and compile with LaTeX.
                </p>
              )}
            </div>

          </div>
        </div>
      </div>
    </>
  );
}

export default function PaperViewPage() {
  return (
    <Suspense fallback={<div className="p-8 text-center text-gray-400 text-sm">Loading paper…</div>}>
      <PaperViewInner />
    </Suspense>
  );
}
