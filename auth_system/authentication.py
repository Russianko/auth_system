from django.contrib.auth import get_user_model
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed

from accounts.security import decode_jwt

# Берем модель пользователя из настроек Django (AUTH_USER_MODEL).
User = get_user_model()


class JWTAuthentication(BaseAuthentication):
    """
    DRF authentication backend для JWT access-токена.

    Ожидает заголовок:
        Authorization: Bearer <token>

    Поведение:
    - нет Authorization / не Bearer -> return None (DRF попробует другие backends или оставит Anonymous)
    - есть Bearer, но токен невалиден/просрочен -> AuthenticationFailed (401)
    - токен валиден и type == "access" -> (user, payload)  -> request.user, request.auth
    """
    keyword = "Bearer"

    def authenticate(self, request):
        auth = request.headers.get("Authorization")
        if not auth:
            return None

        parts = auth.split()
        if len(parts) != 2:
            # Заголовок есть, но формат сломан
            raise AuthenticationFailed("Invalid Authorization header")

        scheme, token = parts[0], parts[1]

        # Разрешаем bearer в любом регистре: Bearer / bearer / BEARER
        if scheme.lower() != self.keyword.lower():
            return None

        payload = decode_jwt(token)
        if not payload:
            raise AuthenticationFailed("Invalid token")

        # Явно разрешаем только access-токены
        if payload.get("type") != "access":
            raise AuthenticationFailed("Invalid token type")

        user_id_str = payload.get("sub")
        if not user_id_str:
            raise AuthenticationFailed("Invalid token payload")

        try:
            user_id = int(user_id_str)
        except (TypeError, ValueError):
            raise AuthenticationFailed("Invalid user id in token")

        try:
            user = User.objects.get(id=user_id, is_active=True)
        except User.DoesNotExist:
            raise AuthenticationFailed("User not found")

        # Можно возвращать payload, чтобы он был доступен как request.auth
        return (user, payload)

    def authenticate_header(self, request):
        # Подсказка клиенту (WWW-Authenticate) при 401
        return self.keyword
