from rest_framework.permissions import BasePermission

"""
    DRF permission: пропускает запрос только если у пользователя есть роль "admin".

    Ожидается, что:
    - request.user — Django user-объект,
    - у него есть поле/связь role,
    - у role есть поле name (например: "admin", "user" и т.п.).
    """
class IsAdminRole(BasePermission):


    def has_permission(self, request, view):
        # Берем пользователя из request:
        user = getattr(request, "user", None)

        # Если пользователя нет или он не залогинен — доступ запрещен сразу. Это защитит от анонимных запросов и сломанных request-ов.
        if not user or not getattr(user, "is_authenticated", False):
            return False

        # Достаем роль пользователя (None, если роль не назначена).
        role = getattr(user, "role", None)

        # Разрешаем доступ только если:
        # 1) роль существует,
        # 2) у роли есть  name,
        # 3) name равно "admin".
        return bool(role and getattr(role, "name", None) == "admin")