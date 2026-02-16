# chat/serializers.py  # Fichier des sérializers DRF (validation des requêtes API)
# Objectif : valider des réponses structurées (texte / choix) pour l'INIT et pour les messages de session

from rest_framework import serializers  # Import du module serializers de DRF


class ReponseSerializer(serializers.Serializer):  # Sérializer pour une réponse structurée
    """
    Représente une réponse structurée envoyée par le client.

    Cas possibles :
    - type="texte" : champ texte obligatoire
    - type="choix_unique" : champ option_id obligatoire
    - type="choix_multiple" : champ option_ids obligatoire
    """  # Docstring : décrit les règles métiers de la réponse
    type = serializers.ChoiceField(choices=["texte", "choix_unique", "choix_multiple"])  # Type de réponse autorisé
    texte = serializers.CharField(required=False, allow_blank=True)  # Texte libre (optionnel selon type)
    option_id = serializers.CharField(required=False, allow_blank=True)  # Option unique sélectionnée (optionnel selon type)
    option_ids = serializers.ListField(child=serializers.CharField(), required=False)  # Liste d'options (optionnel selon type)

    def validate(self, attrs):  # Validation croisée des champs en fonction du type
        t = attrs.get("type")  # Récupère le type de réponse

        if t == "texte":  # Si la réponse est du texte libre
            if not (attrs.get("texte") or "").strip():  # Si le texte est vide après trim
                raise serializers.ValidationError("Pour type='texte', le champ 'texte' est requis.")  # Erreur DRF

        if t == "choix_unique":  # Si la réponse est un choix unique
            if not (attrs.get("option_id") or "").strip():  # Si option_id manquant ou vide
                raise serializers.ValidationError("Pour type='choix_unique', le champ 'option_id' est requis.")  # Erreur DRF

        if t == "choix_multiple":  # Si la réponse est un choix multiple
            option_ids = attrs.get("option_ids") or []  # Récupère la liste ou fallback []
            if not option_ids:  # Si la liste est vide
                raise serializers.ValidationError("Pour type='choix_multiple', le champ 'option_ids' est requis.")  # Erreur DRF

        return attrs  # Retourne les attributs validés


class InitSubmitSerializer(serializers.Serializer):  # Sérializer pour soumettre l'INIT
    """
    Soumission INIT public :
    - description projet sous forme de réponse structurée (type texte).
    """  # Docstring : précise les règles INIT
    reponse = ReponseSerializer(required=True)  # La soumission INIT contient une réponse structurée obligatoire

    def validate(self, attrs):  # Validation spécifique INIT
        rep = attrs["reponse"]  # Récupère la réponse validée
        if rep.get("type") != "texte":  # INIT n'accepte que du texte libre
            raise serializers.ValidationError("INIT n'accepte que type='texte'.")  # Erreur si type incorrect
        return attrs  # Retourne les attributs validés


class ChatMessageSerializer(serializers.Serializer):  # Sérializer pour un message dans une session existante
    """
    Message dans une session existante.
    - session_id requis
    - réponse structurée requise
    """  # Docstring : décrit le payload attendu
    session_id = serializers.CharField(required=True)  # Identifiant de session obligatoire
    reponse = ReponseSerializer(required=True)  # Réponse structurée obligatoire
