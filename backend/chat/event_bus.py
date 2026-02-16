# chat/event_bus.py  # Bus d'événements SSE (temps réel + replay)
# Objectif : envoyer des événements à un client SSE et supporter la reconnexion via Last-Event-ID

import queue  # File thread-safe (Queue) pour stocker des événements en attente
import threading  # Lock pour protéger les structures partagées entre threads
from typing import Dict, List, Optional  # Types pour annotations

_queues: Dict[str, "queue.Queue[dict]"] = {}  # Dictionnaire session_id -> queue temps réel
_buffers: Dict[str, List[dict]] = {}  # Dictionnaire session_id -> buffer d'événements pour replay
_counters: Dict[str, int] = {}  # Dictionnaire session_id -> compteur d'IDs d'événements
_lock = threading.Lock()  # Lock global pour protéger l'accès aux dictionnaires

MAX_BUFFER_SIZE = 200  # Nombre maximum d'événements conservés dans le buffer (anti fuite mémoire)


def _next_id(session_id: str) -> int:  # Génère un nouvel identifiant d'événement
    """Retourne un identifiant d'événement unique (croissant) pour une session donnée."""  # Docstring
    with _lock:  # Verrouille l'accès concurrent
        cur = _counters.get(session_id, 0) + 1  # Incrémente le compteur pour cette session
        _counters[session_id] = cur  # Sauvegarde le nouveau compteur
        return cur  # Retourne l'ID généré


def get_queue(session_id: str) -> "queue.Queue[dict]":  # Récupère la queue de streaming
    """Retourne la queue temps réel associée à la session."""  # Docstring
    with _lock:  # Verrouille l'accès concurrent
        if session_id not in _queues:  # Si aucune queue n'existe encore pour cette session
            _queues[session_id] = queue.Queue()  # Crée une nouvelle queue
        return _queues[session_id]  # Retourne la queue


def publish(session_id: str, event: str, data: dict) -> int:  # Publie un événement
    """
    Publie un événement SSE :
    - push dans queue (temps réel)
    - ajout dans buffer (replay reconnexion)
    Retourne event_id.
    """  # Docstring détaillant la logique
    event_id = _next_id(session_id)  # Génère un id unique pour cet événement
    payload = {"id": event_id, "event": event, "data": data}  # Construit la structure standardisée

    q = get_queue(session_id)  # Récupère la queue temps réel
    q.put(payload)  # Ajoute l'événement dans la queue (stream immédiat)

    with _lock:  # Verrouille le buffer
        if session_id not in _buffers:  # Si buffer inexistant
            _buffers[session_id] = []  # Initialise le buffer
        _buffers[session_id].append(payload)  # Ajoute l'événement au buffer (replay)

        if len(_buffers[session_id]) > MAX_BUFFER_SIZE:  # Si buffer dépasse la limite
            _buffers[session_id] = _buffers[session_id][-MAX_BUFFER_SIZE:]  # Coupe les plus anciens

    return event_id  # Retourne l'identifiant


def replay_from(session_id: str, last_event_id: Optional[int]) -> List[dict]:  # Rejoue les événements manqués
    """
    Renvoie les événements manqués après reconnexion.
    last_event_id : identifiant du dernier event reçu côté client.
    """  # Docstring
    if last_event_id is None:  # Si le client n'a pas donné de Last-Event-ID
        return []  # Pas de replay

    with _lock:  # Verrouille l'accès au buffer
        buf = _buffers.get(session_id, [])  # Récupère le buffer ou []
        return [e for e in buf if int(e.get("id", 0)) > int(last_event_id)]  # Retourne ceux après last_event_id
