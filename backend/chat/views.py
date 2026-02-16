# chat/views.py  # Vues API (DRF) + SSE
# Objectif :
# - INIT public : visible à tous, ne crée pas de session
# - init_submit : crée la session et lance INIT LLM, puis publie la première question via SSE
# - stream : SSE par session (avec replay)
# - messages : reçoit réponse structurée, appelle LOOP LLM, publie question/relance via SSE

import time  # Pour pings SSE
import uuid  # Pour générer un session_id unique

from django.http import StreamingHttpResponse  # Réponse streaming SSE
from rest_framework.decorators import api_view, permission_classes  # Décorateurs DRF
from rest_framework.permissions import AllowAny  # Permissions ouvertes
from rest_framework.response import Response  # Réponse DRF
from rest_framework import status  # Codes HTTP

from .event_bus import get_queue, publish, replay_from  # Bus SSE
from .sse import sse_pack  # Formatage SSE

from .session_store import create_session, get_or_create_state, save_state  # Store sessions
from .utils import call_llm  # Appel LLM

from .serializers import InitSubmitSerializer, ChatMessageSerializer  # Sérializers

from .phase_templates import PHASE_1_TEMPLATE  # Template phase 1
from .prompts import (  # Prompts et builders
    INIT_FOUNDER_SYSTEM,
    LOOP_FOUNDER_SYSTEM,
    render_init_user_prompt,
    render_loop_user_prompt,
)
from .study_state import (  # Fonctions state
    touch_runtime,
    apply_init_payload,
    get_last_asked,
    set_last_asked,
    find_question,
    normalize_next_question,
    pick_next_question_strict,
    apply_loop_payload,
    apply_last_answer_evaluation_to_question,
    update_points_status_by_resolution,
    apply_answer_update_structured,
)

INIT_PUBLIC = {  # Définition de l'écran INIT public
    "id": "INIT_1",  # ID stable de l'écran INIT
    "texte": "Décrivez votre projet en 3 à 5 phrases.",  # Question INIT
    "ui": {  # UI : texte
        "type": "texte",  # Type texte
        "placeholder": "Ex : Je veux lancer ... pour ... dans ...",  # Placeholder
        "aide": "Pas besoin d'être parfait, écrivez simplement.",  # Aide
    },
}


@api_view(["GET"])  # Endpoint GET
@permission_classes([AllowAny])  # Accessible publiquement
def init_public(request):  # Vue INIT public
    """Retourne l'écran INIT public. Aucun état n'est créé ici."""  # Docstring
    return Response({"question_init": INIT_PUBLIC}, status=status.HTTP_200_OK)  # Retour JSON


@api_view(["POST"])  # Endpoint POST
@permission_classes([AllowAny])  # Public
def init_submit(request):  # Soumission INIT
    """
    Soumission INIT :
    - crée une session
    - appelle INIT LLM pour générer PHASE_1
    - choisit la première question
    - publie la question via SSE
    - renvoie session_id
    """  # Docstring
    serializer = InitSubmitSerializer(data=request.data)  # Valide la requête
    if not serializer.is_valid():  # Si invalide
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)  # 400

    description = (serializer.validated_data["reponse"].get("texte") or "").strip()  # Lit description
    if not description:  # Si vide
        return Response({"error": "Description vide."}, status=status.HTTP_400_BAD_REQUEST)  # 400

    session_id = f"sess_{uuid.uuid4().hex}"  # Génère un session_id unique

    state = create_session(session_id=session_id, project_description=description)  # Crée session explicitement
    touch_runtime(state)  # Incrémente runtime

    publish(session_id, "etat", {"etape": "init_demarrage"})  # Event SSE : init démarrage

    user_prompt = render_init_user_prompt(description_projet=description, phase_template_json=PHASE_1_TEMPLATE)  # Prompt INIT user
    llm_json = call_llm(INIT_FOUNDER_SYSTEM, user_prompt)  # Appel LLM INIT

    if (llm_json.get("action") or "") == "error":  # Si erreur LLM
        publish(session_id, "erreur", {"message": "Erreur LLM INIT", "details": llm_json})  # Event erreur
        return Response(  # Retour HTTP erreur
            {"ok": False, "session_id": session_id, "error": "Erreur LLM INIT"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    apply_init_payload(state, llm_json, fallback_description=description)  # Applique INIT dans state

    raw_next = llm_json.get("next_question") or {}  # next_question proposée
    validated_next = normalize_next_question(state, raw_next, action="ask_question")  # Normalise

    if not validated_next:  # Si invalide
        validated_next = pick_next_question_strict(state)  # Fallback ordre strict

    if validated_next:  # Si une question existe
        set_last_asked(state, validated_next["phase_id"], validated_next["point_id"], validated_next["question_id"])  # last_asked
        p, q = find_question(state, validated_next["point_id"], validated_next["question_id"])  # Récupère question complète
        question_payload = {  # Payload question SSE
            "phase_id": validated_next["phase_id"],  # Phase
            "point_id": validated_next["point_id"],  # Point
            "question_id": validated_next["question_id"],  # Question
            "texte": validated_next["text"],  # Texte canonique
            "ui": (q or {}).get("ui") or {"type": "texte"},  # UI (texte/choix)
        }
        publish(session_id, "question", {"action": "ask_question", "question": question_payload})  # Event question
    else:  # Sinon
        publish(session_id, "fin", {"texte": "Étude terminée (aucune question)."} )  # Event fin
        state["runtime"]["last_asked"] = None  # Reset last_asked

    save_state(session_id, state)  # Sauvegarde état
    publish(session_id, "etat", {"etape": "init_termine"})  # Event init terminé

    return Response({"ok": True, "session_id": session_id}, status=status.HTTP_200_OK)  # Renvoie session_id


def stream(request, session_id: str):  # SSE stream
    """
    SSE stream :
    - envoie un event de connexion
    - rejoue les events si Last-Event-ID est fourni
    - diffuse ensuite la queue en continu
    """  # Docstring
    q = get_queue(session_id)  # Récupère la queue temps réel

    last_event_id = request.headers.get("Last-Event-ID")  # Lit Last-Event-ID si présent
    try:  # Conversion robuste
        last_event_id_int = int(last_event_id) if last_event_id else None  # Convertit
    except Exception:  # Si conversion échoue
        last_event_id_int = None  # Ignore replay

    def event_stream():  # Générateur Python
        yield sse_pack("etat", {"connecte": True, "session_id": session_id})  # Event connexion

        for item in replay_from(session_id, last_event_id_int):  # Replay events manqués
            yield sse_pack(item["event"], item["data"], event_id=item["id"])  # Envoie event replay

        last_ping = time.time()  # Dernier ping

        try:  # Boucle de streaming
            while True:  # Tant que connecté
                if time.time() - last_ping > 15:  # Ping toutes les 15s
                    yield ": ping\n\n"  # Ping SSE (commentaire)
                    last_ping = time.time()  # Reset timer

                try:  # Attente d'un event
                    item = q.get(timeout=5)  # Bloque jusqu'à 5s
                except Exception:  # Timeout
                    continue  # Reboucle

                yield sse_pack(item["event"], item["data"], event_id=item.get("id"))  # Envoie l'event

        except GeneratorExit:  # Déconnexion client
            return  # Stop
        except Exception as e:  # Erreur serveur
            print("[SSE] error:", repr(e))  # Log simple
            return  # Stop

    resp = StreamingHttpResponse(event_stream(), content_type="text/event-stream")  # Réponse streaming
    resp["Cache-Control"] = "no-cache"  # Pas de cache
    resp["X-Accel-Buffering"] = "no"  # Désactive buffering nginx
    return resp  # Retour réponse


@api_view(["POST"])  # Endpoint POST
@permission_classes([AllowAny])  # Public (V0)
def send_message(request):  # Message de session
    """
    Reçoit une réponse structurée et exécute LOOP.
    Le résultat (question suivante ou relance) est publié via SSE.
    Le POST renvoie seulement un ACK.
    """  # Docstring
    serializer = ChatMessageSerializer(data=request.data)  # Valide payload
    if not serializer.is_valid():  # Si invalide
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)  # 400

    session_id = serializer.validated_data["session_id"]  # Lit session_id
    reponse = serializer.validated_data["reponse"]  # Lit réponse structurée

    state = get_or_create_state(session_id=session_id, project_description="")  # Charge état (ou crée en dev)
    touch_runtime(state)  # Incrémente tour

    publish(session_id, "etat", {"etape": "loop_demarrage", "tour": state.get("runtime", {}).get("turn", 0)})  # Event loop démarrage

    last = get_last_asked(state)  # Lit last_asked
    if not last:  # Si incohérent
        fallback = pick_next_question_strict(state)  # Fallback strict
        if fallback:  # Si question trouvée
            set_last_asked(state, fallback["phase_id"], fallback["point_id"], fallback["question_id"])  # Set last_asked
            p, q = find_question(state, fallback["point_id"], fallback["question_id"])  # Récupère question
            question_payload = {  # Payload SSE
                "phase_id": fallback["phase_id"],  # Phase
                "point_id": fallback["point_id"],  # Point
                "question_id": fallback["question_id"],  # Question
                "texte": fallback["text"],  # Texte
                "ui": (q or {}).get("ui") or {"type": "texte"},  # UI
            }
            publish(session_id, "question", {"action": "ask_question", "question": question_payload})  # Event question
            save_state(session_id, state)  # Sauvegarde
            return Response({"ok": True}, status=status.HTTP_200_OK)  # ACK

        publish(session_id, "fin", {"texte": "Étude terminée (aucune question restante)."})  # Event fin
        save_state(session_id, state)  # Sauvegarde
        return Response({"ok": True}, status=status.HTTP_200_OK)  # ACK

    user_answer_text = apply_answer_update_structured(  # Stocke réponse et obtient texte final
        state,  # state
        point_id=last["point_id"],  # point courant
        question_id=last["question_id"],  # question courante
        reponse=reponse,  # réponse structurée
    )

    user_prompt = render_loop_user_prompt(state=state, user_answer_text=user_answer_text)  # Prompt LOOP user
    llm_json = call_llm(LOOP_FOUNDER_SYSTEM, user_prompt)  # Appel LLM LOOP

    if (llm_json.get("action") or "") == "error":  # Si erreur LLM
        publish(session_id, "erreur", {"message": "Erreur LLM LOOP", "details": llm_json})  # Event erreur
        save_state(session_id, state)  # Sauvegarde
        return Response({"ok": False, "error": "Erreur LLM LOOP"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)  # 500

    next_q = apply_loop_payload(state, llm_json)  # Applique garde-fous relance + last_asked

    apply_last_answer_evaluation_to_question(  # Persiste sufficient/relance/partial sur question courante
        state,  # state
        point_id=last["point_id"],  # point courant
        question_id=last["question_id"],  # question courante
        llm_json=llm_json,  # json LLM
    )

    update_points_status_by_resolution(state)  # Met à jour status points

    p_cur, q_cur = find_question(state, last["point_id"], last["question_id"])  # Récupère question courante
    if q_cur and q_cur.get("resolution") == "partial":  # Si partial (max relances atteint)
        forced_next = pick_next_question_strict(state)  # Force question suivante
        if forced_next:  # Si existe
            llm_json["action"] = "ask_question"  # Force action
            llm_json["next_question"] = forced_next  # Force next_question
            set_last_asked(state, forced_next["phase_id"], forced_next["point_id"], forced_next["question_id"])  # last_asked
            next_q = forced_next  # Met à jour next_q

    action = llm_json.get("action") or "ask_question"  # Action finale
    candidate_next = llm_json.get("next_question") or next_q  # Candidate next_question
    validated_next = normalize_next_question(state, candidate_next, action=action)  # Normalise

    if not validated_next:  # Si invalide
        validated_next = pick_next_question_strict(state)  # Fallback strict

    if validated_next:  # Si question existe
        set_last_asked(state, validated_next["phase_id"], validated_next["point_id"], validated_next["question_id"])  # last_asked
        p, q = find_question(state, validated_next["point_id"], validated_next["question_id"])  # Question complète

        question_payload = {  # Payload SSE question/relance
            "phase_id": validated_next["phase_id"],  # Phase
            "point_id": validated_next["point_id"],  # Point
            "question_id": validated_next["question_id"],  # Question
            "texte": validated_next["text"],  # Texte
            "ui": (q or {}).get("ui") or {"type": "texte"},  # UI
        }

        if action.lower() == "relance":  # Si relance
            publish(session_id, "relance", {  # Event relance
                "question": question_payload,  # Question reformulée
                "evaluation": llm_json.get("last_answer_evaluation") or {},  # Évaluation
            })
        else:  # Sinon question normale
            publish(session_id, "question", {"action": "ask_question", "question": question_payload})  # Event question

    else:  # Si plus aucune question
        publish(session_id, "fin", {"texte": "Étude terminée (aucune question restante)."})  # Event fin
        state["runtime"]["last_asked"] = None  # Reset

    save_state(session_id, state)  # Sauvegarde state
    publish(session_id, "etat", {"etape": "loop_termine"})  # Event loop terminé

    return Response({"ok": True}, status=status.HTTP_200_OK)  # ACK
