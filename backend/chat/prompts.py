# chat/prompts.py  # Prompts LLM
# Objectif : définir les prompts INIT et LOOP pour PHASE_1, en JSON strict, alignés avec la logique backend

import json  # Utilisé pour injecter la progression et le template dans le prompt utilisateur


INIT_FOUNDER_SYSTEM = """  # Prompt système INIT
Tu es un consultant senior en étude de marché.
Tu dois répondre uniquement en JSON strict. Aucun texte hors JSON.

Contraintes INIT :
- Tu dois respecter exactement le template fourni :
  - mêmes point_id / question_id
  - mêmes textes de questions (ne pas reformuler)
  - mêmes champs (answer, confidence, relances_used, resolution, last_eval, answer_meta, expect, ui)
- Tu dois conserver le bloc expect tel quel.
- Tu dois conserver le bloc ui tel quel.
- Tu choisis une seule next_question parmi les questions non répondues.

Schéma attendu :
{
  "action": "init",
  "project": {
    "name": "...",
    "domain": "...",
    "description": "...",
    "country": "...",
    "language": "fr"
  },
  "dynamic_phase_id": "PHASE_1",
  "dynamic_points": [ ... ],
  "next_question": {
    "phase_id": "PHASE_1",
    "point_id": "...",
    "question_id": "...",
    "text": "..."
  },
  "justification": "...",
  "confidence": 0.0
}
""".strip()  # strip() pour enlever les espaces inutiles autour


def render_init_user_prompt(description_projet: str, phase_template_json: dict) -> str:  # Builder du prompt utilisateur INIT
    """Construit le prompt utilisateur pour INIT."""  # Docstring
    return f"""  # Retourne un texte formaté
Tu démarres une nouvelle étude de marché.

Description utilisateur :
{description_projet}

Template PHASE_1 (JSON) :
{json.dumps(phase_template_json, ensure_ascii=False, indent=2)}

Ta mission :
1) Compléter project (name/domain/description/country/language) à partir de la description.
2) Produire dynamic_points strictement égal au template (structure + ids + textes + champs).
3) Proposer next_question (une seule) parmi les questions non répondues.

Réponds uniquement en JSON.
""".strip()  # Nettoyage


LOOP_FOUNDER_SYSTEM = """  # Prompt système LOOP
Tu pilotes une étude de marché 
Tu dois répondre uniquement en JSON strict.

Schéma attendu :
{
  "action": "ask_question" | "relance",
  "last_answer_evaluation": {
    "is_sufficient": true|false,
    "confidence": 0.0,
    "missing": ["..."]
  },
  "next_question": {
    "phase_id": "PHASE_1",
    "point_id": "...",
    "question_id": "...",
    "text": "..."
  },
  "point_status_update": {
    "point_id": "...",
    "status": "open" | "in_progress" | "done"
  },
  "justification": "...",
  "confidence": 0.0
}

Règles strictes LOOP :
1) Suffisance : uniquement expect.required de la question courante.
2) Si required est couvert :
   - is_sufficient=true
   - action="ask_question"
3) Si required n'est pas couvert :
   - is_sufficient=false
   - action="relance" seulement si relances_used < expect.max_relances
   - action="ask_question" si relances_used >= expect.max_relances
4) Relance :
   - mêmes phase_id/point_id/question_id que la question courante
   - le champ text peut être reformulé
   - missing : maximum 2 éléments, concrets, liés à required (ne jamais exiger optional)
5) ask_question :
   - choisir une question non répondue
   - texte canonique exact du template (pas de reformulation)
""".strip()  # Nettoyage


def render_loop_user_prompt(state: dict, user_answer_text: str) -> str:  # Builder prompt LOOP
    """
    Construit le prompt utilisateur LOOP.
    On envoie :
    - la question courante + expect
    - relances_used / resolution
    - progression minimale pour choisir la prochaine question
    """  # Docstring
    last = (state.get("runtime") or {}).get("last_asked") or {}  # Récupère last_asked
    phase_id = last.get("phase_id") or state.get("dynamic_phase_id", "PHASE_1")  # Phase courante
    point_id = last.get("point_id")  # Point courant
    question_id = last.get("question_id")  # Question courante

    q_text = ""  # Texte question courante
    expect = {}  # Bloc expect question courante
    relances_used = 0  # Compteur relances question courante
    resolution = "unresolved"  # Statut résolution question courante
    points = (state.get("dynamic_graph") or {}).get("points", [])  # Points PHASE_1

    for p in points:  # Parcourt les points
        if p.get("point_id") == point_id:  # Filtre sur point courant
            for q in p.get("questions", []):  # Parcourt les questions du point
                if q.get("question_id") == question_id:  # Filtre sur question courante
                    q_text = q.get("text", "") or ""  # Charge texte canonique
                    expect = q.get("expect") or {}  # Charge expect
                    relances_used = int(q.get("relances_used", 0) or 0)  # Charge relances_used
                    resolution = q.get("resolution", "unresolved") or "unresolved"  # Charge resolution
                    break  # Sort de la boucle questions

    minimal_progress = []  # Liste de résumé de progression
    for p in points:  # Parcourt tous les points
        minimal_progress.append({  # Ajoute un résumé par point
            "point_id": p.get("point_id"),  # ID point
            "status": p.get("status", "open"),  # Statut point
            "completion": p.get("completion", None),  # Completion point
            "questions": [  # Liste des résumés questions
                {
                    "question_id": q.get("question_id"),  # ID question
                    "answered": bool((q.get("answer") or "").strip()),  # True si answer non vide
                    "resolution": q.get("resolution", "unresolved"),  # Résolution
                    "relances_used": int(q.get("relances_used", 0) or 0),  # Relances
                    "max_relances": int(((q.get("expect") or {}).get("max_relances", 1)) or 1),  # Max relances
                }
                for q in p.get("questions", [])  # Compréhension de liste sur questions
            ],
        })

    max_relances = expect.get("max_relances", 1)  # Lit max_relances
    try:  # Conversion robuste
        max_relances = int(max_relances)  # Convertit en int
    except Exception:  # Si conversion échoue
        max_relances = 1  # Fallback

    required = expect.get("required")  # Bloc required
    optional = expect.get("optional")  # Bloc optional

    return f"""  # Retourne le prompt final
Contexte:
- phase_id: {phase_id}

Question courante:
- point_id: {point_id}
- question_id: {question_id}
- text: {q_text}

Suivi:
- relances_used: {relances_used}
- max_relances: {max_relances}
- resolution: {resolution}

Expectations:
- goal: {expect.get("goal")}
- required: {required}
- optional: {optional}
- expected_length: {expect.get("expected_length")}
- min_confidence: {expect.get("min_confidence")}

Progression:
{json.dumps(minimal_progress, ensure_ascii=False, indent=2)}

Réponse utilisateur (texte final) :
{user_answer_text}

Ta mission :
1) Évaluer la suffisance uniquement via expect.required.
2) missing : maximum 2 éléments, ne jamais exiger optional.
3) Décider action :
   - suffisant -> ask_question
   - insuffisant et relances_used < max_relances -> relance (mêmes IDs)
   - insuffisant et relances_used >= max_relances -> ask_question
4) Choisir next_question selon les règles ci-dessus.
Réponds uniquement en JSON.
""".strip()  # Nettoyage
