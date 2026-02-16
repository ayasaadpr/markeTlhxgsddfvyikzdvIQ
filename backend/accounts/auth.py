import os
from django.contrib.auth.models import User
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed

DEV_MODE = os.environ.get("DEV_MODE", "False").lower() == "true"
DEV_USER_ID = os.environ.get("DEV_USER_ID", "dev_user_123")


class DevOrClerkAuthentication(BaseAuthentication):
    """
    Development mode:
    - Automatically authenticates every request as DEV_USER_ID.

    Production mode:
    - Expects Authorization: Bearer <JWT>
    - Clerk verification should be implemented later.
    """

    def authenticate(self, request):
        if DEV_MODE:
            user, _ = User.objects.get_or_create(
                username=DEV_USER_ID,
                defaults={"is_staff": True}
            )
            return (user, None)

        auth = request.headers.get("Authorization", "")
        if not auth.startswith("Bearer "):
            raise AuthenticationFailed("Missing Bearer token")

        raise AuthenticationFailed("Clerk JWT verification not implemented")
