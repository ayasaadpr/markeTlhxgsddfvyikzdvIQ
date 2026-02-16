"use client";

import { useMemo, useState } from "react";
import type { Reponse, SSEQuestionPayload } from "@/types/chat";

export default function QuestionRenderer({
  question,
  onSubmit,
  missing,
  disabled,
}: {
  question: SSEQuestionPayload;
  onSubmit: (rep: Reponse) => void;
  missing?: string[];
  disabled?: boolean;
}) {
  const ui = question.ui || { type: "texte" as const };

  const [texte, setTexte] = useState("");
  const [optionId, setOptionId] = useState("");
  const [optionIds, setOptionIds] = useState<string[]>([]);

  const options = useMemo(() => ui.options || [], [ui.options]);

  function submit() {
    if (ui.type === "texte") {
      onSubmit({ type: "texte", texte });
      setTexte("");
      return;
    }
    if (ui.type === "choix_unique") {
      onSubmit({ type: "choix_unique", option_id: optionId });
      setOptionId("");
      return;
    }
    if (ui.type === "choix_multiple") {
      onSubmit({ type: "choix_multiple", option_ids: optionIds });
      setOptionIds([]);
      return;
    }
  }

  const canSend =
    !disabled &&
    ((ui.type === "texte" && !!texte.trim()) ||
      (ui.type === "choix_unique" && !!optionId) ||
      (ui.type === "choix_multiple" && optionIds.length > 0));

  return (
    <div style={{ padding: 16, border: "1px solid #ddd", borderRadius: 12 }}>
      <div style={{ fontSize: 12, opacity: 0.7 }}>
        {question.phase_id} / {question.point_id} / {question.question_id}
      </div>

      <h3 style={{ marginTop: 8 }}>{question.texte}</h3>

      {missing && missing.length > 0 && (
        <div style={{ marginTop: 8, padding: 10, background: "#fff3cd", borderRadius: 8 }}>
          <div style={{ fontWeight: 600 }}>Informations manquantes :</div>
          <ul style={{ margin: 0, paddingLeft: 18 }}>
            {missing.map((m, i) => (
              <li key={i}>{m}</li>
            ))}
          </ul>
        </div>
      )}

      {ui.type === "texte" && (
        <>
          <textarea
            value={texte}
            onChange={(e) => setTexte(e.target.value)}
            placeholder={ui.placeholder || ""}
            rows={4}
            style={{ width: "100%", padding: 12, marginTop: 10 }}
            disabled={disabled}
          />
          <div style={{ marginTop: 6, fontSize: 12, opacity: 0.8 }}>{ui.aide}</div>
        </>
      )}

      {ui.type === "choix_unique" && (
        <div style={{ marginTop: 10 }}>
          {options.map((o) => (
            <label key={o.id} style={{ display: "block", marginBottom: 6 }}>
              <input
                type="radio"
                name={`${question.point_id}_${question.question_id}`}
                value={o.id}
                checked={optionId === o.id}
                onChange={() => setOptionId(o.id)}
                disabled={disabled}
              />{" "}
              {o.label}
            </label>
          ))}
          <div style={{ marginTop: 6, fontSize: 12, opacity: 0.8 }}>{ui.aide}</div>
        </div>
      )}

      {ui.type === "choix_multiple" && (
        <div style={{ marginTop: 10 }}>
          {options.map((o) => (
            <label key={o.id} style={{ display: "block", marginBottom: 6 }}>
              <input
                type="checkbox"
                value={o.id}
                checked={optionIds.includes(o.id)}
                onChange={() => {
                  setOptionIds((prev) => (prev.includes(o.id) ? prev.filter((x) => x !== o.id) : [...prev, o.id]));
                }}
                disabled={disabled}
              />{" "}
              {o.label}
            </label>
          ))}
          <div style={{ marginTop: 6, fontSize: 12, opacity: 0.8 }}>{ui.aide}</div>
        </div>
      )}

      <button onClick={submit} disabled={!canSend} style={{ marginTop: 12, padding: 10 }}>
        Envoyer
      </button>
    </div>
  );
}
