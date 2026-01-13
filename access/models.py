from django.db import models

"""
Роль пользователя в системе (RBAC).

Примеры:
- admin
- manager
- user

unique=True гарантирует, что две роли с одинаковым именем создать нельзя.
"""

class Role(models.Model):

    name = models.CharField(max_length=50, unique=True)

    def __str__(self):
        # В админке/логах/дебаге роль будет отображаться понятным текстом.
        return self.name


class BusinessElement(models.Model):
    """
    "Бизнес-элемент" (объект доступа) для правил.

    Это обычно код ресурса/сущности/раздела, к которому регулируем доступ:
    - "orders"
    - "users"
    - "reports"
    - "settings.billing"
    и т.п.

    code — машинный идентификатор (уникальный).
    description — человеческое описание, чтобы понимать смысл элемента.
    """
    code = models.CharField(max_length=100, unique=True)
    description = models.TextField()

    def __str__(self):
        return self.code


class AccessRoleRule(models.Model):
    """
    Правило доступа (permission matrix) для пары:
    (роль) * (бизнес-элемент)

    Поля *_all_permission используются для расширенных прав ко всем объектам,
    когда логика различает:
    - доступ к своим объектам (обычное read/update/delete)
    - доступ ко всем объектам (read_all/update_all/delete_all)
    """

    role = models.ForeignKey(
        Role,
        on_delete=models.CASCADE,  # если роль удалили — удаляем и все её правила
    )

    # отношение к бизнес элементу
    element = models.ForeignKey(
        BusinessElement,
        on_delete=models.CASCADE,
    ) # если элемент удалили — правила по нему тоже удаляем

    # -- READ --
    # Разрешение на чтение
    read_permission = models.BooleanField(default=False)

    # Разрешение на чтение всех объектов данного элемента.
    read_all_permission = models.BooleanField(default=False)

    # -- CREATE --
    # Разрешения на создание элементов
    create_permission = models.BooleanField(default=False)

    # -- UPDATE --
    # Разрешенение на обновление
    update_permission = models.BooleanField(default=False)

    # Разрешение на обновление всех объектов
    update_all_permission = models.BooleanField(default=False)

    # -- DELETE --
    # Разрешение на удаление
    delete_permission = models.BooleanField(default=False)

    # --\\-- всех объектов
    delete_all_permission = models.BooleanField(default=False)

    class Meta:
        # Не более 1 строки правила для применения
        unique_together = ('role', 'element')
