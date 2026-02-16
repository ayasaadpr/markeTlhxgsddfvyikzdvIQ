"use client";

import { useEffect, useMemo, useState } from "react";
import { useParams } from "next/navigation"; // récupère sessionId depuis l'URL
import { postMessage, streamUrl } from "@/lib/api";
import { useSSE } from "@/hooks/useSSE";
import QuestionRenderer from "@/components/QuestionRenderer";
import ChatFeed, { FeedItem } from "@/components/ChatFeed";
import type { Reponse } from "@/types/chat";

export default function SessionPage() {
  // Récupération du paramètre dynamique depuis l'URL: /session/[sessionId]
  const params = useParams();

  // Next renvoie parfois string | string[] => on force string
  const sessionId = (params?.sessionId as string) || "";

  // URL du stream SSE (dépend du sessionId)
  const url = useMemo(() => {
    // Sécurité: tant qu'on n'a pas sessionId, on ne crée pas l'URL
    if (!sessionId) return null;
    return streamUrl(sessionId);
  }, [sessionId]);

  // Connexion SSE (si url=null, le hook doit simplement ne rien faire)
  const sse = useSSE(url);

  // Fil de discussion local (assistant + user)
  const [feed, setFeed] = useState<FeedItem[]>([]);

  // Ajoute automatiquement la question (ou relance) au fil dès qu'elle change.
  useEffect(() => {
    if (!sse.currentQuestion) return;

    const text = sse.currentQuestion.texte;

    setFeed((prev) => {
      const last = prev[prev.length - 1];

      // Anti-duplication simple: si le dernier message assistant est identique, on ne re-ajoute pas
      if (last?.role === "assistant" && last.text === text) return prev;

      return [...prev, { role: "assistant", text }];
    });
  }, [sse.currentQuestion?.texte]);

  // Envoi d'une réponse utilisateur au backend
  async function send(rep: Reponse) {
    // Texte affichable dans le feed pour la réponse utilisateur
    const visible =
      rep.type === "texte"
        ? rep.texte
        : rep.type === "choix_unique"
        ? rep.option_id
        : rep.option_ids.join(", ");

    setFeed((prev) => [...prev, { role: "user", text: visible }]);

    // Sécurité: ne pas envoyer si sessionId absent
    if (!sessionId) return;

    // Envoi au backend
    await postMessage({ session_id: sessionId, reponse: rep });
  }

  return (
    <main style={{ display: "grid", gridTemplateColumns: "1fr 420px", gap: 16 }}>
      <div>
        <h2 style={{ padding: 16 }}>Session: {sessionId || "..."}</h2>

        <ChatFeed items={feed} />

        {sse.finishedText && (
          <div style={{ padding: 16, fontWeight: 700 }}>
            Fin: {sse.finishedText}
          </div>
        )}

        {sse.error && (
          <div style={{ padding: 16, color: "red" }}>
            Erreur: {sse.error}
          </div>
        )}
      </div>

      <div style={{ padding: 16 }}>
        {!sessionId ? (
          <div style={{ padding: 16, border: "1px solid #ddd", borderRadius: 12 }}>
            SessionId manquant dans l’URL.
          </div>
        ) : sse.currentQuestion ? (
          <QuestionRenderer
            question={sse.currentQuestion}
            missing={sse.relanceMissing}
            onSubmit={send}
            disabled={!sse.connected}
          />
        ) : (
          <div style={{ padding: 16, border: "1px solid #ddd", borderRadius: 12 }}>
            {sse.connected ? "En attente de question..." : "Connexion SSE..."}
          </div>
        )}
      </div>
    </main>
  );
}
