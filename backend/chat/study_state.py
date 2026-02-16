# chat/study_state.py
# Gestion StudyState (PHASE_1 uniquement) :
# - Ordre strict des questions
# - Résolution par "sufficient" ou "partial"
# - Réponses structurées : texte / choix_unique / choix_multiple
# - Auto-skip de Q1B si Q1 != "autre"

from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
from typing import Any, Dict, Optional, Tuple


def now_iso() -> str:
    """Retourne un timestamp ISO 8601 en UTC."""
    return datetime.now(timezone.utc).isoformat()


DEFAULT_STUDY_STATE: Dict[str, Any] = {
    "version": "1.0",
    "mode": "single",
    "project": {
        "name": "",
        "domain": "",
        "description": "",
        "country": "",
        "language": "fr",
    },
    "dynamic_phase_id": "PHASE_1",
    "dynamic_graph": {"points": []},
    "runtime": {
        "created_at": now_iso(),
        "updated_at": now_iso(),
        "last_asked": None,
        "turn": 0,
    },
}


def new_state(project_description: str = "") -> Dict[str, Any]:
    """Construit un nouvel état à partir du default, sans mutation globale."""
    st = deepcopy(DEFAULT_STUDY_STATE)
    st["project"]["description"] = (project_description or "").strip()
    st["runtime"]["created_at"] = now_iso()
    st["runtime"]["updated_at"] = now_iso()
    st["runtime"]["turn"] = 0
    st["runtime"]["last_asked"] = None
    return st


def touch_runtime(state: Dict[str, Any]) -> None:
    """Incrémente turn et met à jour updated_at."""
    rt = state.setdefault("runtime", {})
    rt["turn"] = int(rt.get("turn", 0)) + 1
    rt["updated_at"] = now_iso()


def set_last_asked(state: Dict[str, Any], phase_id: str, point_id: str, question_id: str) -> None:
    """Met à jour la dernière question posée."""
    state.setdefault("runtime", {})["last_asked"] = {
        "phase_id": phase_id,
        "point_id": point_id,
        "question_id": question_id,
    }
    state["runtime"]["updated_at"] = now_iso()


def get_last_asked(state: Dict[str, Any]) -> Optional[Dict[str, str]]:
    """Retourne runtime.last_asked."""
    return (state.get("runtime") or {}).get("last_asked")


def find_point(state: Dict[str, Any], point_id: str) -> Optional[Dict[str, Any]]:
    """Retourne le point par point_id, ou None si absent."""
    for p in state.get("dynamic_graph", {}).get("points", []):
        if p.get("point_id") == point_id:
            return p
    return None


def find_question_in_point(point: Dict[str, Any], question_id: str) -> Optional[Dict[str, Any]]:
    """Retourne la question par question_id dans un point."""
    for q in point.get("questions", []):
        if q.get("question_id") == question_id:
            return q
    return None


def find_question(
    state: Dict[str, Any],
    point_id: str,
    question_id: str,
) -> Tuple[Optional[Dict[str, Any]], Optional[Dict[str, Any]]]:
    """Retourne (point, question)."""
    p = find_point(state, point_id)
    if not p:
        return None, None
    q = find_question_in_point(p, question_id)
    return p, q


def apply_init_payload(state: Dict[str, Any], llm_json: Dict[str, Any], fallback_description: str = "") -> None:
    """Applique INIT : hydrate project, charge points/questions, initialise champs manquants."""
    project = llm_json.get("project") or {}

    state["project"] = {
        "name": project.get("name", "") or "",
        "domain": project.get("domain", "") or "",
        "description": (project.get("description") or fallback_description or "").strip(),
        "country": project.get("country", "") or "",
        "language": project.get("language", "fr") or "fr",
    }

    state["dynamic_phase_id"] = "PHASE_1"

    dynamic_points = llm_json.get("dynamic_points") or []
    state.setdefault("dynamic_graph", {})["points"] = dynamic_points

    for p in state.get("dynamic_graph", {}).get("points", []):
        p.setdefault("completion", None)
        p.setdefault("status", "open")
        for q in p.get("questions", []):
            q.setdefault("answer", None)
            q.setdefault("confidence", None)
            q.setdefault("relances_used", 0)
            q.setdefault("resolution", "unresolved")
            q.setdefault("last_eval", None)
            q.setdefault("answer_meta", None)
            q.setdefault("ui", {"type": "texte"})
            q.setdefault("expect", {})

    next_q = llm_json.get("next_question") or {}
    if next_q.get("phase_id") and next_q.get("point_id") and next_q.get("question_id"):
        set_last_asked(state, next_q["phase_id"], next_q["point_id"], next_q["question_id"])

    state["runtime"]["updated_at"] = now_iso()


def _question_max_relances(q: dict) -> int:
    """Retourne expect.max_relances avec fallback à 0."""
    expect = q.get("expect") or {}
    try:
        return int(expect.get("max_relances", 0))
    except Exception:
        return 0


def is_question_resolved(q: dict) -> bool:
    """True si la question est sufficient ou partial."""
    return q.get("resolution") in ("sufficient", "partial")


def update_points_status_by_resolution(state: dict) -> None:
    """Marque un point done si toutes ses questions sont résolues, et positionne completion."""
    points = state.get("dynamic_graph", {}).get("points", [])
    for p in points:
        questions = p.get("questions", []) or []
        if not questions:
            continue

        all_resolved = all(is_question_resolved(q) for q in questions)
        if not all_resolved:
            if p.get("status") == "open":
                any_answer = any(bool((q.get("answer") or "").strip()) for q in questions)
                if any_answer:
                    p["status"] = "in_progress"
            continue

        p["status"] = "done"
        any_partial = any(q.get("resolution") == "partial" for q in questions)
        p["completion"] = "partial" if any_partial else "complete"

    state["runtime"]["updated_at"] = now_iso()


def pick_next_question_strict(state: dict) -> Optional[dict]:
    """Retourne la prochaine question non résolue selon l'ordre strict du graphe."""
    phase_id = "PHASE_1"
    for p in state.get("dynamic_graph", {}).get("points", []):
        if p.get("status") == "done":
            continue
        for q in p.get("questions", []):
            if is_question_resolved(q):
                continue
            if not (q.get("answer") or "").strip():
                return {
                    "phase_id": phase_id,
                    "point_id": p.get("point_id"),
                    "question_id": q.get("question_id"),
                    "text": q.get("text", ""),
                }
    return None


def normalize_next_question(state: dict, next_q: dict, action: Optional[str] = None) -> Optional[dict]:
    """Valide et normalise next_question. En ask_question : impose texte canonique."""
    if not isinstance(next_q, dict):
        return None

    point_id = next_q.get("point_id")
    question_id = next_q.get("question_id")
    if not point_id or not question_id:
        return None

    p, q = find_question(state, point_id, question_id)
    if not p or not q:
        return None

    if is_question_resolved(q):
        return None

    phase_id = next_q.get("phase_id") or "PHASE_1"
    canonical_text = ((q or {}).get("text") or "").strip()
    proposed_text = (next_q.get("text") or "").strip()

    if (action or "").lower() == "ask_question":
        text = canonical_text
    else:
        text = proposed_text or canonical_text

    return {
        "phase_id": phase_id,
        "point_id": point_id,
        "question_id": question_id,
        "text": text,
    }


def apply_last_answer_evaluation_to_question(state: dict, point_id: str, question_id: str, llm_json: dict) -> None:
    """Persiste la décision du LLM (sufficient / relance / partial) sur la question courante."""
    p, q = find_question(state, point_id, question_id)
    if not p or not q:
        return

    q.setdefault("relances_used", 0)
    q.setdefault("resolution", "unresolved")
    q.setdefault("last_eval", None)

    action = (llm_json.get("action") or "").lower()
    lae = llm_json.get("last_answer_evaluation") or {}

    q["last_eval"] = lae

    is_sufficient = bool(lae.get("is_sufficient"))
    if is_sufficient:
        q["resolution"] = "sufficient"
        state["runtime"]["updated_at"] = now_iso()
        return

    if action == "relance":
        q["relances_used"] = int(q.get("relances_used", 0)) + 1
        max_rel = _question_max_relances(q)
        if q["relances_used"] >= max_rel:
            q["resolution"] = "partial"

    state["runtime"]["updated_at"] = now_iso()


def apply_loop_payload(state: dict, llm_json: dict) -> dict:
    """Applique point_status_update + garde-fou relance + met à jour last_asked."""
    next_q = (llm_json.get("next_question") or {})
    action = (llm_json.get("action") or "").lower()

    last = (state.get("runtime") or {}).get("last_asked") or {}
    cur_phase = last.get("phase_id") or "PHASE_1"
    cur_point = last.get("point_id")
    cur_qid = last.get("question_id")

    psu = llm_json.get("point_status_update") or {}
    if psu.get("point_id") and psu.get("status"):
        p = find_point(state, psu["point_id"])
        if p:
            p["status"] = psu["status"]

    if action == "relance" and cur_point and cur_qid:
        if next_q.get("phase_id") != cur_phase or next_q.get("point_id") != cur_point or next_q.get("question_id") != cur_qid:
            _, q = find_question(state, cur_point, cur_qid)
            forced_text = (next_q.get("text") or ((q or {}).get("text") if q else "") or "").strip()
            next_q = {"phase_id": cur_phase, "point_id": cur_point, "question_id": cur_qid, "text": forced_text}
            llm_json["next_question"] = next_q

    if next_q.get("phase_id") and next_q.get("point_id") and next_q.get("question_id"):
        set_last_asked(state, next_q["phase_id"], next_q["point_id"], next_q["question_id"])

    state["runtime"]["updated_at"] = now_iso()
    return next_q


def _label_for_option(q: dict, option_id: str) -> str:
    """Retourne le label pour une option_id via q.ui.options. Fallback : option_id."""
    ui = q.get("ui") or {}
    for opt in ui.get("options", []) or []:
        if opt.get("id") == option_id:
            return (opt.get("label") or option_id).strip()
    return option_id


def _force_resolve_question(state: dict, point_id: str, question_id: str, resolution: str) -> None:
    """Force la résolution d'une question (sufficient/partial) sans passer par le LLM."""
    p, q = find_question(state, point_id, question_id)
    if not p or not q:
        return
    q["resolution"] = resolution
    q.setdefault("relances_used", 0)
    q.setdefault("last_eval", None)
    state["runtime"]["updated_at"] = now_iso()


def _auto_handle_q1b_after_q1(state: dict, point_id: str) -> None:
    """
    Règle métier :
    - Si Q1 (choix_unique) != 'autre' alors Q1B est inutile :
      on marque Q1B en sufficient automatiquement.
    - Si Q1 == 'autre', on laisse Q1B unresolved pour qu'elle soit posée.
    """
    p, q1 = find_question(state, point_id, "Q1")
    if not p or not q1:
        return

    meta = q1.get("answer_meta") or {}
    option_id = (meta.get("option_id") or "").strip()

    if option_id and option_id != "autre":
        _force_resolve_question(state, point_id, "Q1B", "sufficient")


def apply_answer_update_structured(state: dict, point_id: str, question_id: str, reponse: dict) -> str:
    """
    Enregistre une réponse structurée sur la question courante.
    Retourne le texte final enregistré (utilisé ensuite dans le prompt LLM).
    """
    p, q = find_question(state, point_id, question_id)
    if not p or not q:
        return ""

    rep_type = reponse.get("type")

    if rep_type == "texte":
        texte = (reponse.get("texte") or "").strip()
        q["answer"] = texte
        q["answer_meta"] = {"type": "texte"}
        saved_text = texte

    elif rep_type == "choix_unique":
        option_id = (reponse.get("option_id") or "").strip()
        label = _label_for_option(q, option_id)
        q["answer"] = label
        q["answer_meta"] = {"type": "choix_unique", "option_id": option_id}
        saved_text = label

    elif rep_type == "choix_multiple":
        option_ids = reponse.get("option_ids") or []
        labels = [_label_for_option(q, oid) for oid in option_ids]
        text = ", ".join(labels)
        q["answer"] = text
        q["answer_meta"] = {"type": "choix_multiple", "option_ids": option_ids}
        saved_text = text

    else:
        q["answer"] = str(reponse)
        q["answer_meta"] = {"type": "inconnu"}
        saved_text = q["answer"]

    if p.get("status") == "open":
        p["status"] = "in_progress"

    # Cas spécial : Q1 et Q1B (auto-skip conditionnel)
    if question_id == "Q1":
        _auto_handle_q1b_after_q1(state, point_id)

    state["runtime"]["updated_at"] = now_iso()
    return saved_text
