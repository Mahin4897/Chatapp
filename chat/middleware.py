from urllib.parse import parse_qs

from channels.db import database_sync_to_async
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from rest_framework_simplejwt.tokens import AccessToken


User = get_user_model()


class HybridJWTAuthMiddleware:
    """
    Correct ASGI middleware for Django Channels.
    """

    def __init__(self, inner):
        self.inner = inner

    async def __call__(self, scope, receive, send):
        scope["user"] = await self.get_user(scope)

        return await self.inner(scope, receive, send)

    # -------------------------
    # TOKEN EXTRACTION
    # -------------------------
    def get_token(self, scope):
        headers = dict(scope.get("headers", []))

        # 1. Cookie (dj-rest-auth)
        cookie = headers.get(b"cookie", b"").decode()

        for part in cookie.split(";"):
            name, _, value = part.strip().partition("=")
            if name == "access":
                return value

        # 2. Authorization header
        auth = headers.get(b"authorization")

        if auth:
            try:
                auth = auth.decode()
                prefix, token = auth.split()
                if prefix.lower() == "bearer":
                    return token
            except Exception:
                pass

        # 3. Query param
        query_string = scope.get("query_string", b"").decode()
        params = parse_qs(query_string)

        return params.get("token", [None])[0]

    # -------------------------
    # USER RESOLUTION
    # -------------------------
    @database_sync_to_async
    def get_user(self, scope):
        token = self.get_token(scope)

        if not token:
            return AnonymousUser()

        try:
            access = AccessToken(token)
            user_id = access.get("user_id")

            return User.objects.get(id=user_id)

        except Exception:
            return AnonymousUser()
