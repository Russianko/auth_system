from rest_framework.authentication import BaseAuthentication, get_authorization_header
from rest_framework.exceptions import AuthenticationFailed

from accounts.models import User
from accounts.security import decode_jwt


class JWTAuthentication(BaseAuthentication):
    """
    DRF authentication backend для JWT (access token).

    Ожидаемый формат заголовка:
        Authorization: Bearer <token>

    Поведение:
    - если заголовка нет или он не Bearer → возвращаем None (DRF попробует другие auth-классы,
      либо оставит request.user = AnonymousUser)
    - если заголовок есть, но кривой/токен невалиден → кидаем AuthenticationFailed (HTTP 401)
    - если токен валиден → возвращаем (user, payload)
      payload попадет в request.auth, user в request.user
    """
    keyword = "Bearer"

    def authenticate(self, request):
        # get_authorization_header возвращает значение Authorization как bytes, ожидаем: [b"Bearer", b"<token>"]
        auth = get_authorization_header(request).split()

        # Если заголовок отсутствует, это НЕ ошибка аутентификации, а "просто не аутентифицирован".
        # DRF корректно обработает это как AnonymousUser, если нет других auth backends.
        if not auth:
            return None  # нет заголовка Authorization

        # Если схема не Bearer, не вмешиваемся (вдруг стоит BasicAuth / SessionAuth и т.п.).
        if auth[0].lower() != self.keyword.lower().encode():
            return None

        # Если формат Bearer, но токен отсутствует/лишние части это уже ошибка.
        if len(auth) != 2:
            raise AuthenticationFailed("Invalid Authorization header")

        # auth[1] — это bytes с токеном; приводим к строке.
        token = auth[1].decode("utf-8")

        # Декодируем и проверяем JWT (подпись/срок жизни и т.п. внутри decode_jwt).
        payload = decode_jwt(token)
        if not payload:
            # decode_jwt вернул None/False → считаем токен невалидным.
            raise AuthenticationFailed("Invalid token")

        # Явно разрешены только access-токены.
        if payload.get("type") != "access":
            raise AuthenticationFailed("Invalid token type")

        # sub (subject) используем как user_id.
        # Предполагается, что sub хранится как строка.
        user_id_str = payload.get("sub")
        if not user_id_str:
            raise AuthenticationFailed("Invalid token payload")

        # Преобразуем sub в int (если у нас User.id — integer).
        try:
            user_id = int(user_id_str)
        except ValueError:
            raise AuthenticationFailed("Invalid user id in token")

        # Ищем активного пользователя.
        # filter().first() возвращает None вместо исключения, удобно для "не найден" случаев.
        user = User.objects.filter(id=user_id, is_active=True).first()
        if not user:
            raise AuthenticationFailed("User not found")

        # DRF ожидает кортеж (user, auth).
        # user станет request.user, payload станет request.auth.
        return (user, payload)

    def authenticate_header(self, request):
        # Подсказываем клиенту, какую схему аутентификации использовать (WWW-Authenticate).
        # DRF добавит это в 401 ответы.
        return "Bearer"
