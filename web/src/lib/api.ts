/**
 * Client for the FastAPI RAG backend.
 *
 * Requests go to same-origin `/api/...`, which `next.config.ts` rewrites to the
 * backend, so the browser never needs the backend's origin (and there is no CORS
 * preflight in the common case).
 */

export type Role = "user" | "assistant";

export interface ChatMessage {
  role: Role;
  content: string;
}

export interface Source {
  id: string | null;
  chapter: number | string | null;
  verse: number | string | null;
  commentator: string | null;
  distance: number | null;
  text: string;
  /** How the graph led here: a topic the question names, or a commentator's cross-reference. */
  via?: { kind: "topic"; id: string; label: string } | { kind: "link"; verse: string; by: string[] } | null;
}

export interface Health {
  status: string;
  chunks: number;
  embedding: string;
}

export async function fetchHealth(signal?: AbortSignal): Promise<Health> {
  const response = await fetch("/api/health", { signal });
  if (!response.ok) throw new Error(`Backend returned ${response.status}`);
  return response.json();
}

export interface ChatOptions {
  commentatorCount: number;
}

interface StreamHandlers {
  onSources?: (sources: Source[]) => void;
  onToken?: (text: string) => void;
  onError?: (message: string) => void;
}

/**
 * POST the conversation and consume the SSE reply.
 *
 * EventSource only speaks GET, so the stream is parsed by hand: split the body
 * on blank lines and read the `event:` / `data:` fields of each frame.
 */
export async function streamChat(
  messages: ChatMessage[],
  options: ChatOptions,
  handlers: StreamHandlers,
  signal?: AbortSignal,
): Promise<void> {
  const response = await fetch("/api/chat/stream", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ messages, commentator_count: options.commentatorCount }),
    signal,
  });

  if (!response.ok || !response.body) {
    throw new Error(`Backend returned ${response.status}`);
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });

    let boundary = buffer.indexOf("\n\n");
    while (boundary !== -1) {
      dispatchFrame(buffer.slice(0, boundary), handlers);
      buffer = buffer.slice(boundary + 2);
      boundary = buffer.indexOf("\n\n");
    }
  }
}

function dispatchFrame(frame: string, handlers: StreamHandlers): void {
  let event = "message";
  const dataLines: string[] = [];

  for (const line of frame.split("\n")) {
    if (line.startsWith("event:")) event = line.slice(6).trim();
    else if (line.startsWith("data:")) dataLines.push(line.slice(5).trim());
  }
  if (dataLines.length === 0) return;

  let payload: unknown;
  try {
    payload = JSON.parse(dataLines.join("\n"));
  } catch {
    return;
  }

  if (event === "sources") handlers.onSources?.(payload as Source[]);
  else if (event === "token") handlers.onToken?.((payload as { text: string }).text);
  else if (event === "error") handlers.onError?.((payload as { message: string }).message);
}
