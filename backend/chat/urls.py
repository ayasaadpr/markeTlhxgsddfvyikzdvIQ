# chat/urls.py  # Routes URL pour l'app chat
# Objectif : exposer INIT public, init_submit, SSE stream et messages

from django.urls import path  # Import path
from . import views  # Import des vues

urlpatterns = [  # Liste des routes
    path("init/", views.init_public, name="init_public"),  # GET : retourne écran INIT public
    path("init/submit/", views.init_submit, name="init_submit"),  # POST : crée session et lance INIT
    path("stream/<str:session_id>/", views.stream, name="stream"),  # GET : SSE stream par session
    path("messages/", views.send_message, name="send_message"),  # POST : message/réponse pour une session
]
