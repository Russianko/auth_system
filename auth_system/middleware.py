from django.utils.deprecation import MiddlewareMixin
from accounts.security import decode_jwt
from accounts.models import User


class AuthMiddleware(MiddlewareMixin):
    """
    Промежуточный слой (middleware), который пытается аутентифицировать пользователя
    по JWT в заголовке Authorization.

    Формат заголовка:
        Authorization: Bearer <access_token>

    Что делает:
    - если токена нет или он невалиден - оставляет request.user = None
    - если токен валиден - подтягивает пользователя из БД и кладет в request.user

    ВАЖНО:
    - Такой middleware дублирует функциональность DRF authentication (JWTAuthentication).
      Обычно в DRF достаточно auth-класса, а middleware нужен только если
      аутентификация требуется вне DRF (обычные Django views, template views и т.п.).
    """
    def process_request(self, request):
        # По умолчанию считаем, что пользователь не установлен.
        request.user = None

        # Достаем Authorization.
        auth = request.headers.get("Authorization")
        if not auth:
            return  # заголовка нет - выходим молча

        # Поддерживаем только Bearer.
        if not auth.startswith("Bearer "):
            return  # не Bearer - выходим молча

        # Вырезаем токен после "Bearer ".
        token = auth.split(" ", 1)[1].strip()

        # Декодируем JWT (проверка подписи + exp внутри decode_jwt).
        payload = decode_jwt(token)

        # если payload пустой - токен невалиден.
        if not payload:
            return


        user_id = payload.get("sub")
        if not user_id:
            return

        try:
            # Ищем активного пользователя.
            user = User.objects.get(id=int(user_id), is_active=True)
        except (User.DoesNotExist, ValueError):
            # ValueError: если sub не приводится к int
            return

        # Успех: дальше в обработчиках можно использовать request.user.
        request.user = user
