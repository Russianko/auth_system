from django.db import models
from django.utils import timezone
from django.conf import settings


class User(models.Model):
    """
    Кастомная модель пользователя (упрощенная, НЕ django.contrib.auth.User).

    Важно:
    - Здесь нет наследования от AbstractBaseUser/PermissionsMixin,
      поэтому часть "стандартной" Django-аутентификации не используется.


    Поля:
    - email: уникальный логин
    - first_name/last_name/patronymic: ФИО (patronymic опционально)
    - password_hash: хэш пароля (не хранить сырой пароль!)
    - role: ссылка на Role (RBAC)
    - is_active: флаг активности (можно блокировать пользователя)
    - created_at: дата создания
    """
    email = models.EmailField(unique=True)

    # Имя/фамилия обязательные, отчество опционально.
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    patronymic = models.CharField(max_length=100, blank=True)

    # Здесь предполагается, что сохраняется хэш (например bcrypt/argon2/pbkdf2).
    # Название password_hash подсвечивает, что это НЕ plaintext.
    password_hash = models.CharField(max_length=255)

    # Роль пользователя. PROTECT запрещает удаление роли, если к ней привязаны пользователи.

    role = models.ForeignKey(
        'access.Role',
        on_delete=models.PROTECT,
        related_name='users'
    )

    # Если is_active=False логин/доступ можно запрещать.
    is_active = models.BooleanField(default=True)

    # Автоматически проставляется при создании записи.
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        # Удобное отображение в админке/логах.
        return self.email

    # --- Совместимость с ожиданиями Django/DRF ---
    @property
    def is_authenticated(self):
        """
        Возвращаем True, чтобы DRF permission-классы,
        которая проверяет request.user.is_authenticated, работали.
        """
        return True

    @property
    def is_anonymous(self):
        """
        У обычного пользователя должно быть False.
        """
        return False


class RefreshToken(models.Model):
    """
    Модель "белого списка" refresh-токенов (точнее их идентификаторов).

    Использование refresh в БД:
    - logout: можно отозвать токен (revocation)
    - refresh rotation: при каждом обновлении выдавать новый refresh и отзывать старый
    - аудит/контроль: видеть активные сессии пользователя

    Важно:
    - Обычно хранят НЕ сам токен, а jti (JWT ID) или хэш токена,
      чтобы утечка БД не дала злоумышленнику готовые refresh'и.
    """
    # Если пользователь удаляется удаляются его refresh-токены.
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="refresh_tokens"
    )

    # Идентификатор токена (JWT ID).
    # Делаем unique=True, чтобы один и тот же токен нельзя было записать дважды.
    jti = models.CharField(max_length=64, unique=True)

    # revoked_at != None означает, что токен отозван (logout/rotation/компрометация).
    revoked_at = models.DateTimeField(null=True, blank=True)

    # Срок годности refresh-токена (дублируем exp из JWT, удобно для запросов/чистки).
    expires_at = models.DateTimeField()

    # Когда запись токена появилась в БД (момент выдачи/ротации).
    created_at = models.DateTimeField(auto_now_add=True)

    def is_active_token(self) -> bool:
        """
        Проверка "активен ли токен прямо сейчас":
        - не отозван
        - не истек по времени
        """
        if self.revoked_at is not None:
            return False
        return self.expires_at > timezone.now()

    def revoke(self):
        """
        Отзыв токена (logout или refresh rotation).
        update_fields ускоряет сохранение: обновляем только revoked_at.
        """
        self.revoked_at = timezone.now()
        self.save(update_fields=["revoked_at"])
