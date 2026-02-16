import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

# Charge .env AVANT de lire les variables
load_dotenv(BASE_DIR.parent / ".env")          # si .env est dans backend/

# -----------------------------
# Core configuration
# -----------------------------
SECRET_KEY = os.environ["DJANGO_SECRET_KEY"]
DEBUG = os.environ.get("DEBUG", "False").lower() == "true"

ALLOWED_HOSTS = [
    host.strip()
    for host in os.environ.get("ALLOWED_HOSTS", "").split(",")
    if host.strip()
]


# -----------------------------
# Installed applications
# -----------------------------
INSTALLED_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    #"django.contrib.admin",

    "corsheaders",
    "rest_framework",

    #"accounts",
    #"studies",
    "chat",
    #"markets",
    

]


# -----------------------------
# Middleware
# -----------------------------
MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",

    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "corsheaders.middleware.CorsMiddleware",

]


# -----------------------------
# URLs / WSGI
# -----------------------------
ROOT_URLCONF = "marketiq.urls"
WSGI_APPLICATION = "marketiq.wsgi.application"


# -----------------------------
# Database
# -----------------------------

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}



# -----------------------------
# Redis / Celery
# -----------------------------
#REDIS_URL = os.environ["REDIS_URL"]
#CELERY_BROKER_URL = os.environ["CELERY_BROKER_URL"]
#CELERY_RESULT_BACKEND = os.environ["CELERY_RESULT_BACKEND"]


# -----------------------------
# Django cache (Redis)
# -----------------------------
# Redis DB 1 is reserved for Django cache.
#CACHES = {
 #   "default": {
  #      "BACKEND": "django_redis.cache.RedisCache",
   #     "LOCATION": "redis://redis:6379/1",
    #    "OPTIONS": {
     #       "CLIENT_CLASS": "django_redis.client.DefaultClient",
      #  },
    #}
#}


# -----------------------------
# CORS
# -----------------------------
CORS_ALLOWED_ORIGINS = [os.environ["FRONTEND_ORIGIN"]]
CORS_ALLOW_CREDENTIALS = True


# -----------------------------
# Django REST Framework
# -----------------------------
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "accounts.auth.DevOrClerkAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
     "DEFAULT_RENDERER_CLASSES": [
        "rest_framework.renderers.JSONRenderer",
    ]
}


# -----------------------------
# External APIs
# -----------------------------
load_dotenv()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
ALPHA_VANTAGE_API_KEY = os.environ.get("ALPHA_VANTAGE_API_KEY")


# -----------------------------
# Static files
# -----------------------------
STATIC_URL = "static/"
