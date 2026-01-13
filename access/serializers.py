from rest_framework import serializers
from access.models import Role, BusinessElement, AccessRoleRule


class RoleSerializer(serializers.ModelSerializer):
    """
    Сериализатор для  Role.

    Используется в API, когда нужно:
    - вывести список ролей,
    - создать/обновить роль (если у тебя это разрешено),
    - вернуть роль в составе других сущностей.

    Возвращаем только id и name, потому что роль сейчас минималистичная.
    """
    class Meta:
        model = Role
        fields = ["id", "name"]


class BusinessElementSerializer(serializers.ModelSerializer):
    """
    Сериализатор для BusinessElement.

    BusinessElement описывает "что именно" мы защищаем правилами доступа:
    code — машинный идентификатор,
    description — человекочитаемое описание.
    """
    class Meta:
        model = BusinessElement
        fields = ["id", "code", "description"]


class AccessRoleRuleSerializer(serializers.ModelSerializer):
    """
    Сериализатор для AccessRoleRule (правила доступа).

     добавляем удобные поля:
    - role_name: для фронта/одминки
    - element_code: чтобы сразу видеть код бизнес-элемента

    Эти поля read_only:
    - вычисляются через связи,
    - изменения через role/element (FK).
    """

    # Читаемое имя роли: берем из связанной модели Role (role.name).

    role_name = serializers.CharField(source="role.name", read_only=True)

    # Читаемый код элемента: берем из связанной модели element.code
    element_code = serializers.CharField(source="element.code", read_only=True)

    class Meta:
        model = AccessRoleRule

        # Полный набор полей правила:
        # - role / element: связи (FK), которые обычно отправляем/получаем как id
        # - role_name / element_code: удобные отображаемые поля для UI/таблиц
        # - *_permission: флаги прав доступа
        fields = [
            "id",
            "role", "role_name",
            "element", "element_code",
            "read_permission", "read_all_permission",
            "create_permission",
            "update_permission", "update_all_permission",
            "delete_permission", "delete_all_permission",
        ]