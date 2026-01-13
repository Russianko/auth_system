from rest_framework.permissions import BasePermission
from access.models import AccessRoleRule


class HasElementPermission(BasePermission):
    """
    Проверяет доступ к элементу RBAC (orders/products/shops/users/...)
    по правилам AccessRoleRule для роли request.user.role
    """
    element_code = None  # можно задавать в наследниках, но у нас обычно задаёт view

    def _get_element_code(self, view):
        # приоритет: view.element_code (как у MockBaseView/OrdersMockView)
        code = getattr(view, "element_code", None)
        if code:
            return code
        # fallback: если вдруг задавали на permission
        code = getattr(self, "element_code", None)
        return code

    def has_permission(self, request, view):
        # ВАЖНО: element_code задаётся во view (MockBaseView -> наследники)
        element_code = getattr(view, "element_code", None) or getattr(self, "element_code", None)
        if not element_code:
            # если вьюха не объявила элемент — не блокируем
            return True

        role = getattr(request.user, "role", None)
        if not role:
            return False

        rule = (
            AccessRoleRule.objects
            .select_related("role", "element")
            .filter(role=role, element__code=element_code)
            .first()
        )
        if not rule:
            return False

        m = request.method.upper()

        if m in ("GET", "HEAD", "OPTIONS"):
            return bool(rule.read_permission or rule.read_all_permission)

        if m == "POST":
            return bool(rule.create_permission)

        if m in ("PUT", "PATCH"):
            return bool(rule.update_permission or rule.update_all_permission)

        if m == "DELETE":
            return bool(rule.delete_permission or rule.delete_all_permission)

        return False


class HasElementPermissionByMethod(HasElementPermission):
    """
    Метод-зависимая проверка:
    GET/HEAD/OPTIONS -> read
    POST -> create
    PUT/PATCH -> update
    DELETE -> delete
    """

    def has_permission(self, request, view):
        element_code = self._get_element_code(view)
        if not element_code:
            return True

        role = getattr(request.user, "role", None)
        if not role:
            return False

        rule = (
            AccessRoleRule.objects
            .select_related("role", "element")
            .filter(role=role, element__code=element_code)
            .first()
        )
        if not rule:
            return False

        m = request.method.upper()

        if m in ("GET", "HEAD", "OPTIONS"):
            return bool(rule.read_permission or rule.read_all_permission)

        if m == "POST":
            return bool(rule.create_permission)

        if m in ("PUT", "PATCH"):
            return bool(rule.update_permission or rule.update_all_permission)

        if m == "DELETE":
            return bool(rule.delete_permission or rule.delete_all_permission)

        return False
