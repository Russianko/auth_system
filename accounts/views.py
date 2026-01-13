from datetime import timedelta
from uuid import uuid4
from django.conf import settings
from django.utils import timezone
from rest_framework import status
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from accounts.models import User, RefreshToken
from accounts.security import make_access_jwt, make_refresh_jwt, decode_jwt
from accounts.serializers import (
    RegisterSerializer,
    LoginSerializer,
    UserSerializer,
    RefreshSerializer,
)
from access.permissions import HasElementPermission, HasElementPermissionByMethod


class RegisterView(APIView):
    """
    POST /register
    Регистрация нового пользователя.

    Особенности:
    - authentication_classes = []: регистрация доступна без JWT
    - permission_classes = []: нет ограничений по ролям (кроме валидаторов)

    Возвращает: данные пользователя (без пароля), HTTP 201.
    """
    authentication_classes = []
    permission_classes = []

    def post(self, request):
        # Валидируем входные данные.
        s = RegisterSerializer(data=request.data)
        s.is_valid(raise_exception=True)

        # s.save() вызывает create() сериализатора, где:
        # - пароль будет захеширован
        # - роль по умолчанию выставится "user"
        user = s.save()

        return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)


class LoginView(APIView):
    """
    POST /login
    Логин по email+password.

    Возвращает пару токенов:
    - access (короткий) для запросов к API
    - refresh (длинный) для обновления access

    Также сохраняем refresh в БД (через jti), чтобы можно было:
    - делать logout (ревокацию)
    - проверять, что refresh не отозван/не истек
    """
    authentication_classes = []
    permission_classes = []

    def post(self, request):
        s = LoginSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        user = s.validated_data["user"]

        # Выпускаем access-токен.
        access = make_access_jwt(user.id)

        # Выпускаем refresh-токен с уникальным jti (JWT ID).
        # jti сохраняем в БД вместо хранения самого refresh.
        jti = uuid4().hex
        refresh = make_refresh_jwt(user.id, jti)

        # Сохраняем запись refresh-токена в БД: это "разрешенный" refresh.
        RefreshToken.objects.create(
            user=user,
            jti=jti,
            # expires_at дублирует exp внутри JWT, чтобы быстро проверять/чистить по БД.
            expires_at=timezone.now()
            + timedelta(seconds=settings.JWT_REFRESH_EXPIRE_SECONDS),
        )

        return Response(
            {"access": access, "refresh": refresh},
            status=status.HTTP_200_OK
        )


class RefreshView(APIView):
    """
    POST /refresh
    Обновление access-токена по refresh-токену.

    Логика:
    - декодируем refresh JWT
    - проверяем type == "refresh"
    - достаем jti и sub
    - ищем jti в БД среди не отозванных и не истекших
    - выдаем новый access

    Примечание:
    - Здесь не реализована refresh rotation (когда refresh тоже меняется).
      Сейчас refresh живет до истечения или logout.
    """
    authentication_classes = []
    permission_classes = []

    def post(self, request):
        s = RefreshSerializer(data=request.data)
        s.is_valid(raise_exception=True)

        refresh_token = s.validated_data["refresh"]

        # Проверяем подпись/exp у refresh.
        payload = decode_jwt(refresh_token)
        if not payload:
            raise AuthenticationFailed("Invalid token")

        # Защита от подсовывания access вместо refresh.
        if payload.get("type") != "refresh":
            raise AuthenticationFailed("Invalid token type")

        # jti нужен для проверки в БД, sub — user_id.
        jti = payload.get("jti")
        user_id = payload.get("sub")
        if not jti or not user_id:
            raise AuthenticationFailed("Invalid token payload")

        # Проверяем, что refresh еще "разрешен":
        # - jti существует
        # - revoked_at пустой
        # - expires_at больше текущего времени
        # - принадлежит нужному пользователю
        rt = RefreshToken.objects.filter(
            jti=jti,
            revoked_at__isnull=True,
            expires_at__gt=timezone.now(),
            user_id=int(user_id),
        ).first()

        if not rt:
            raise AuthenticationFailed("Refresh token revoked/expired")

        # Выпускаем новый access.
        access = make_access_jwt(int(user_id))
        return Response({"access": access}, status=status.HTTP_200_OK)


class LogoutView(APIView):
    """
    POST /logout
    Логаут через refresh-токен.

    - если refresh невалиден/не refresh → возвращаем 204 (идемпотентно)
    - если валиден → помечаем токен отозванным (revoked_at)
    - всегда 204, чтобы "logout" можно было вызывать повторно без ошибок
    """
    authentication_classes = []
    permission_classes = []

    def post(self, request):
        s = RefreshSerializer(data=request.data)
        s.is_valid(raise_exception=True)

        payload = decode_jwt(s.validated_data["refresh"])
        if not payload or payload.get("type") != "refresh":
            # Идемпотентность: если токен мусор, просто считаем что "вышли".
            return Response(status=status.HTTP_204_NO_CONTENT)

        jti = payload.get("jti")
        if jti:
            # update() без загрузки объекта быстрее и не вызывает save().
            RefreshToken.objects.filter(
                jti=jti, revoked_at__isnull=True
            ).update(revoked_at=timezone.now())

        return Response(status=status.HTTP_204_NO_CONTENT)


class CanReadUsers(HasElementPermission):
    """
    Пример "статического" permission-класса:
    дает доступ к элементу users, если есть read_permission.

    Сейчас этот класс в файле нигде не используется (ниже используется ByMethod),
    но может пригодиться для конкретных view, где доступ строго на чтение.
    """
    element_code = "users"
    permission_field = "read_permission"


class MeView(APIView):
    """
    /me
    Эндпоинт для работы с "собой".

    Permission chain:
    - IsAuthenticated: пользователь должен быть аутентифицирован (JWTAuthentication)
    - HasElementPermissionByMethod: проверяет права по element_code="users"
      и выбирает нужный флаг в зависимости от HTTP-метода (GET/PATCH/DELETE).

    Поведение:
    - GET: вернуть профиль
    - PATCH: частично обновить поля профиля (ФИО/отчество)
    - DELETE: "мягкое удаление" (деактивация is_active=False)
    """
    permission_classes = [IsAuthenticated, HasElementPermissionByMethod]
    element_code = "users"

    def get(self, request):
        # request.user выставлен authentication backend'ом.
        return Response(UserSerializer(request.user).data)

    def patch(self, request):
        # Обновляем только разрешенные поля.
        user: User = request.user
        for field in ("first_name", "last_name", "patronymic"):
            if field in request.data:
                setattr(user, field, request.data[field])

        # update_fields ускоряет сохранение: обновляем только перечисленные колонки.
        user.save(update_fields=["first_name", "last_name", "patronymic"])
        return Response(UserSerializer(user).data)

    def delete(self, request):
        # "Soft delete": не удаляем запись из БД, а деактивируем.
        # Это удобно для аудита и восстановления.
        user: User = request.user
        user.is_active = False
        user.save(update_fields=["is_active"])
        return Response(status=status.HTTP_204_NO_CONTENT)