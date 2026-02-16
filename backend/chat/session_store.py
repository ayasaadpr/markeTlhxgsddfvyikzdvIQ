# chat/session_store.py  # Stockage en mémoire des sessions (V0)
# Objectif : conserver l'état par session_id tant que le serveur tourne

from __future__ import annotations  # Annotations futures

from typing import Any, Dict  # Types typing
from .study_state import new_state  # Constructeur d'état


_SESSIONS: Dict[str, Dict[str, Any]] = {}  # Dictionnaire global : session_id -> state


def has_session(session_id: str) -> bool:  # Vérifie existence session
    """Retourne True si la session existe déjà en mémoire."""  # Docstring
    return session_id in _SESSIONS  # Test d'existence


def create_session(session_id: str, project_description: str = "") -> Dict[str, Any]:  # Crée session explicitement
    """
    Crée explicitement une session.
    À utiliser dans init_submit pour garantir que la session démarre au submit.
    """  # Docstring
    st = new_state(project_description=project_description)  # Crée un nouvel état
    _SESSIONS[session_id] = st  # Stocke en mémoire
    return st  # Retourne l'état


def get_or_create_state(session_id: str, project_description: str = "") -> Dict[str, Any]:  # Récupère ou crée
    """
    Retourne l'état d'une session.
    Si la session n'existe pas, elle est créée (utile en dev).
    """  # Docstring
    if session_id not in _SESSIONS:  # Si session absente
        _SESSIONS[session_id] = new_state(project_description=project_description)  # Crée état
    return _SESSIONS[session_id]  # Retourne état


def save_state(session_id: str, state: Dict[str, Any]) -> None:  # Sauvegarde
    """Sauvegarde l'état de session en mémoire."""  # Docstring
    _SESSIONS[session_id] = state  # Remplace l'état stocké
