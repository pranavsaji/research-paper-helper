export const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export interface SSEEvent {
  event: string;
  data: Record<string, unknown>;
}

export async function startResearch(topic: string): Promise<EventSource> {
  const res = await fetch(`${API_BASE}/api/research/start`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ topic }),
  });

  if (!res.ok) throw new Error("Failed to start research");

  // The response itself is an SSE stream — we need to get the session_id first.
  // We stream manually using ReadableStream so we can also extract session_id.
  return res as unknown as EventSource;
}

export async function streamResearch(
  topic: string,
  onEvent: (event: SSEEvent) => void,
  onDone: (sessionId: string) => void,
  onError: (err: string) => void
): Promise<void> {
  const res = await fetch(`${API_BASE}/api/research/start`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ topic }),
  });

  if (!res.ok || !res.body) {
    onError("Failed to start research pipeline");
    return;
  }

  await readSSEStream(res.body, onEvent, (sessionId) => onDone(sessionId), onError);
}

export async function streamWriting(
  sessionId: string,
  ideaId: number,
  notes: string,
  onEvent: (event: SSEEvent) => void,
  onDone: () => void,
  onError: (err: string) => void
): Promise<void> {
  const res = await fetch(`${API_BASE}/api/research/${sessionId}/select`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ idea_id: ideaId, notes }),
  });

  if (!res.ok || !res.body) {
    onError("Failed to start writing pipeline");
    return;
  }

  await readSSEStream(res.body, onEvent, () => onDone(), onError);
}

export async function streamFeedback(
  sessionId: string,
  section: string,
  feedback: string,
  onEvent: (event: SSEEvent) => void,
  onDone: () => void,
  onError: (err: string) => void
): Promise<void> {
  const res = await fetch(`${API_BASE}/api/research/${sessionId}/feedback`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ section, feedback }),
  });

  if (!res.ok || !res.body) {
    onError("Failed to submit feedback");
    return;
  }

  await readSSEStream(res.body, onEvent, () => onDone(), onError);
}

async function readSSEStream(
  body: ReadableStream<Uint8Array>,
  onEvent: (event: SSEEvent) => void,
  onComplete: (sessionId: string) => void,
  onError: (err: string) => void
): Promise<void> {
  const reader = body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  let sessionId = "";
  // SSE sends "event:" and "data:" on separate lines — track across lines
  let pendingEventType = "message";

  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split("\n");
      buffer = lines.pop() ?? "";

      for (const line of lines) {
        if (line.startsWith("event: ")) {
          // Store event type; will be applied on the next "data:" line
          pendingEventType = line.slice(7).trim();
        } else if (line.startsWith("data: ")) {
          try {
            const eventData = JSON.parse(line.slice(6));
            const parsed: SSEEvent = { event: pendingEventType, data: eventData };
            onEvent(parsed);

            if (parsed.event === "pipeline_complete") {
              sessionId = (parsed.data.session_id as string) || sessionId;
            }
          } catch {
            // malformed data line, skip
          }
          // Reset after each data line
          pendingEventType = "message";
        }
      }
    }
  } catch (err) {
    onError(String(err));
  } finally {
    reader.releaseLock();
    onComplete(sessionId);
  }
}

export async function getPapers(sessionId: string) {
  const res = await fetch(`${API_BASE}/api/research/${sessionId}/papers`);
  return res.json();
}

export async function getIdeas(sessionId: string) {
  const res = await fetch(`${API_BASE}/api/research/${sessionId}/ideas`);
  return res.json();
}

export async function getVenues(sessionId: string) {
  const res = await fetch(`${API_BASE}/api/research/${sessionId}/venues`);
  return res.json();
}

export async function uploadPaper(sessionId: string, file: File) {
  const form = new FormData();
  form.append("file", file);
  const res = await fetch(`${API_BASE}/api/research/${sessionId}/upload`, {
    method: "POST",
    body: form,
  });
  return res.json();
}

export async function getExport(sessionId: string) {
  const res = await fetch(`${API_BASE}/api/research/${sessionId}/export`);
  return res.json();
}

export function downloadFile(sessionId: string, fileType: "latex" | "pdf" | "bibtex") {
  const extMap = { latex: "paper.tex", pdf: "paper.pdf", bibtex: "references.bib" };
  const a = document.createElement("a");
  a.href = `${API_BASE}/api/research/${sessionId}/download/${fileType}`;
  a.download = extMap[fileType];
  a.click();
}
