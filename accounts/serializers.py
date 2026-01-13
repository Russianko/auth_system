from rest_framework import serializers
from accounts.models import User
from access.models import Role
from accounts.security import hash_password, verify_password


class RefreshSerializer(serializers.Serializer):
    """
    Serializer для эндпоинта refresh.
    Ожидает строку refresh-токена:
      { "refresh": "<jwt>" }
    """
    refresh = serializers.CharField()


class RegisterSerializer(serializers.Serializer):
    """
    Регистрация пользователя.

    Принимаем:
    - email + ФИО
    - password + password_repeat

    Возвращаем/создаем:
    - User с захешированным password_hash
    - роль по умолчанию: "user"
    """
    email = serializers.EmailField()
    first_name = serializers.CharField(max_length=100)
    last_name = serializers.CharField(max_length=100)
    patronymic = serializers.CharField(max_length=100, required=False, allow_blank=True)

    # Пароли помечаем write_only, чтобы они не "утекли" в ответ API.
    password = serializers.CharField(min_length=6, write_only=True)
    password_repeat = serializers.CharField(min_length=6, write_only=True)

    def validate_email(self, value):
        """
        Валидатор поля email.
        Запрещаем повторную регистрацию на тот же email.
        """
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError("Email already registered.")
        return value

    def validate(self, attrs):
        """
        Валидатор на уровне всего объекта.
        Проверяем совпадение пароля и подтверждения.
        """
        if attrs["password"] != attrs["password_repeat"]:
            raise serializers.ValidationError({"password_repeat": "Passwords do not match."})
        return attrs

    def create(self, validated_data):
        """
        Создание пользователя из валидированных данных.

        Важно:
        - password_repeat не нужен для создания → убираем
        - password хешируем и кладем в password_hash
        - роль ставим по умолчанию "user"
        """
        validated_data.pop("password_repeat")
        password = validated_data.pop("password")

        # Роль по умолчанию. Предполагаем, что роль "user" заранее существует в БД.
        # Если роли может не быть (в чистой базе), стоит использовать get_or_create или делать seed.
        role = Role.objects.get(name="user")

        user = User.objects.create(
            role=role,
            password_hash=hash_password(password),
            **validated_data,
        )
        return user


class LoginSerializer(serializers.Serializer):
    """
    Логин пользователя по email + password.

    Задача сериализатора:
    - проверить корректность учетных данных
    - вернуть user в attrs, чтобы view мог выдать токены

    Мы намеренно не возвращаем детали "email существует/не существует",
    чтобы не помогать перебору пользователей (user enumeration).
    """
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        """
        Проверяем:
        - пользователь существует
        - пользователь активен
        - пароль совпадает с password_hash
        """
        try:
            user = User.objects.get(email=attrs["email"])
        except User.DoesNotExist:
            # Одинаковая ошибка для "нет юзера" и "неверный пароль" → безопаснее.
            raise serializers.ValidationError("Invalid credentials.")

        # Если пользователь выключен/заблокирован — не пускаем.
        if not user.is_active:
            raise serializers.ValidationError("User is inactive.")

        # Сверяем пароль с bcrypt-хешем.
        if not verify_password(attrs["password"], user.password_hash):
            raise serializers.ValidationError("Invalid credentials.")

        # Кладем пользователя в attrs, чтобы дальше view мог использовать его.
        attrs["user"] = user
        return attrs


class UserSerializer(serializers.ModelSerializer):
    """
    Serializer для вывода информации о пользователе.

    role выводим не как FK id, а как строку role.name,
    чтобы клиенту было удобнее показывать (и не делать лишний запрос).
    """
    role = serializers.CharField(source="role.name", read_only=True)

    class Meta:
        model = User

        # Отдаем базовую публичную информацию о пользователе.
        fields = ("id", "email", "first_name", "last_name", "patronymic", "role", "is_active", "created_at")

        # read_only_fields:
        # - id/created_at: системные поля
        # - email: если по бизнес-логике email нельзя менять после регистрации
        # - role/is_active: обычно управляется админом/системой, а не самим пользователем
        read_only_fields = ("id", "email", "role", "is_active", "created_at")