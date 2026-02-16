import type {
  InitPublicResponse,
  InitSubmitRequest,
  InitSubmitResponse,
  ChatMessageRequest,
} from "@/types/chat";

const BASE = process.env.NEXT_PUBLIC_BACKEND_URL || "http://127.0.0.1:8000/api/chat";

async function http<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, init);
  if (!res.ok) {
    const text = await res.text().catch(() => "");
    throw new Error(`HTTP ${res.status} ${res.statusText} - ${text}`);
  }
  return res.json() as Promise<T>;
}

export function getInitPublic(): Promise<InitPublicResponse> {
  return http<InitPublicResponse>(`${BASE}/init/`);
}

export function postInitSubmit(payload: InitSubmitRequest): Promise<InitSubmitResponse> {
  return http<InitSubmitResponse>(`${BASE}/init/submit/`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export function postMessage(payload: ChatMessageRequest): Promise<{ ok: boolean }> {
  return http<{ ok: boolean }>(`${BASE}/messages/`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export function streamUrl(sessionId: string): string {
  return `${BASE}/stream/${encodeURIComponent(sessionId)}/`;
}
