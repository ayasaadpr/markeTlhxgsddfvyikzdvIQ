import { useEffect, useRef, useState } from "react";
import type { SSEQuestionPayload, SSERelancePayload } from "@/types/chat";

type SSEState = {
  connected: boolean;
  currentQuestion?: SSEQuestionPayload;
  relanceMissing?: string[];
  finishedText?: string;
  error?: string;
  lastEventType?: "question" | "relance" | "fin" | "erreur" | "etat";
};

export function useSSE(url: string | null) {
  const [state, setState] = useState<SSEState>({ connected: false });
  const esRef = useRef<EventSource | null>(null);

  useEffect(() => {
    if (!url) return;

    const es = new EventSource(url);
    esRef.current = es;

    const onEtat = () => {
      setState((s) => ({ ...s, connected: true, lastEventType: "etat" }));
    };

    const onQuestion = (ev: MessageEvent) => {
      const data = JSON.parse(ev.data);
      const q: SSEQuestionPayload = data.question;
      setState((s) => ({
        ...s,
        connected: true,
        lastEventType: "question",
        currentQuestion: q,
        relanceMissing: undefined,
        finishedText: undefined,
        error: undefined,
      }));
    };

    const onRelance = (ev: MessageEvent) => {
      const data: SSERelancePayload = JSON.parse(ev.data);
      setState((s) => ({
        ...s,
        connected: true,
        lastEventType: "relance",
        currentQuestion: data.question,
        relanceMissing: data.evaluation?.missing || [],
        finishedText: undefined,
        error: undefined,
      }));
    };

    const onFin = (ev: MessageEvent) => {
      const data = JSON.parse(ev.data);
      setState((s) => ({
        ...s,
        connected: true,
        lastEventType: "fin",
        finishedText: data.texte,
        currentQuestion: undefined,
      }));
    };

    const onErreur = (ev: MessageEvent) => {
      const data = JSON.parse(ev.data);
      setState((s) => ({
        ...s,
        connected: false,
        lastEventType: "erreur",
        error: data.message || "Erreur",
      }));
    };

    es.addEventListener("etat", onEtat as any);
    es.addEventListener("question", onQuestion as any);
    es.addEventListener("relance", onRelance as any);
    es.addEventListener("fin", onFin as any);
    es.addEventListener("erreur", onErreur as any);

    es.onerror = () => {
      setState((s) => ({ ...s, connected: false }));
    };

    return () => {
      es.close();
      esRef.current = null;
    };
  }, [url]);

  return state;
}
