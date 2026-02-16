# chat/sse.py  # Utilitaires SSE
# Objectif : formater correctement les événements au format text/event-stream

import json  # Pour sérialiser les payloads en JSON
from typing import Optional  # Type Optional pour l'event_id


def sse_pack(event: str, data: dict, event_id: Optional[int] = None) -> str:  # Formate un événement SSE
    """
    Formate un événement SSE.
    - event: nom de l'événement
    - data: payload JSON
    - event_id: id d'événement (utile pour Last-Event-ID)
    """  # Docstring
    lines = []  # Liste de lignes SSE à assembler
    if event_id is not None:  # Si un id est fourni
        lines.append(f"id: {event_id}")  # Ligne SSE id
    lines.append(f"event: {event}")  # Ligne SSE event
    lines.append("data: " + json.dumps(data, ensure_ascii=False))  # Ligne SSE data en JSON
    lines.append("")  # Ligne vide obligatoire pour terminer un event SSE
    return "\n".join(lines) + "\n"  # Assemble et renvoie le bloc final
