"use client";

import { useEffect, useState } from "react";
import { getInitPublic, postInitSubmit } from "@/lib/api";
import type { InitPublicResponse } from "@/types/chat";

export default function InitForm({
  onSessionCreated,
}: {
  onSessionCreated: (sessionId: string) => void;
}) {
  const [initData, setInitData] = useState<InitPublicResponse | null>(null);
  const [texte, setTexte] = useState("");
  const [loading, setLoading] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  // Récupère la question INIT publique au chargement de la page
  useEffect(() => {
    getInitPublic()
      .then(setInitData)
      .catch((e) => setErr(String((e as any)?.message || e)));
  }, []);

  // Soumission du texte INIT -> création session -> redirection
  async function submit() {
    setLoading(true);
    setErr(null);
    try {
      const res = await postInitSubmit({
        reponse: { type: "texte", texte },
      });

      // Stockage local pour refresh éventuel
      sessionStorage.setItem("marketiq_session_id", res.session_id);

      // Signal au parent (page.tsx) pour naviguer
      onSessionCreated(res.session_id);
    } catch (e) {
      setErr(String((e as any)?.message || e));
    } finally {
      setLoading(false);
    }
  }

  if (err) {
    return (
      <div style={{ padding: 16, border: "1px solid red", borderRadius: 10 }}>
        Erreur: {err}
      </div>
    );
  }

  if (!initData) {
    return <div style={{ padding: 16 }}>Chargement INIT...</div>;
  }

  const q = initData.question_init;

  return (
    <div style={{ maxWidth: 720 }}>
      <h2 style={{ marginBottom: 8 }}>Initialisation</h2>
      <p style={{ marginTop: 0 }}>{q.texte}</p>

      <textarea
        value={texte}
        onChange={(e) => setTexte(e.target.value)}
        placeholder={q.ui.placeholder || ""}
        rows={6}
        style={{ width: "100%", padding: 12 }}
      />

      {q.ui.aide && (
        <div style={{ marginTop: 8, fontSize: 12, opacity: 0.8 }}>
          {q.ui.aide}
        </div>
      )}

      <button
        onClick={submit}
        disabled={loading || !texte.trim()}
        style={{ marginTop: 12, padding: 10 }}
      >
        {loading ? "Envoi..." : "Démarrer la session"}
      </button>
    </div>
  );
}
