# chat/utils.py  # Couche utilitaire d'appel au LLM
# Objectif : appeler OpenAI et forcer une réponse JSON, avec gestion d'erreurs robuste

import json  # Pour parser le JSON renvoyé par le modèle
from decouple import config  # Pour lire OPENAI_API_KEY depuis l'environnement
from openai import OpenAI  # SDK OpenAI

client = OpenAI(api_key=config("OPENAI_API_KEY"))  # Client OpenAI initialisé avec la clé API


def call_llm(system_prompt: str, user_prompt: str) -> dict:  # Fonction d'appel LLM
    """Appelle le LLM et renvoie un dict JSON. Retourne un dict d'erreur en cas de problème."""  # Docstring
    try:  # Bloc principal (réseau, parsing, etc.)
        resp = client.chat.completions.create(  # Appel Chat Completions
            model="gpt-4o-mini",  # Modèle choisi
            messages=[  # Messages système + utilisateur
                {"role": "system", "content": system_prompt},  # Prompt système
                {"role": "user", "content": user_prompt},  # Prompt user
            ],
            temperature=0.2,  # Température faible pour stabilité
            response_format={"type": "json_object"},  # Force JSON strict
        )

        content = resp.choices[0].message.content  # Contenu texte renvoyé par le modèle
        return json.loads(content)  # Parse et retourne un dict

    except json.JSONDecodeError:  # Si le modèle renvoie un JSON invalide
        return {  # Retourne un dict d'erreur structuré
            "action": "error",  # Action d'erreur
            "error_type": "invalid_json",  # Type d'erreur
            "error": "JSON invalide renvoyé par le LLM",  # Message
            "raw": content if "content" in locals() else None,  # Contenu brut si disponible
        }

    except Exception as e:  # Toute autre exception
        return {  # Retourne un dict d'erreur
            "action": "error",  # Action d'erreur
            "error_type": "exception",  # Type générique
            "error": str(e),  # Message exception
        }
