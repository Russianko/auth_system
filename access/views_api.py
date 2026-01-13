from rest_framework.generics import (
    ListCreateAPIView, RetrieveUpdateDestroyAPIView
)

from access.models import Role, BusinessElement, AccessRoleRule
from access.serializers import (
    RoleSerializer, BusinessElementSerializer, AccessRoleRuleSerializer
)
from access.admin_permissions import IsAdminRole


# Роли
class RolesView(ListCreateAPIView):
    """
    /roles
    - GET: список ролей
    - POST: создать роль

    GenericAPIView от DRF (ListCreateAPIView), чтобы не писать CRUD руками.
    Доступ ограничен: только пользователи с ролью admin (IsAdminRole).
    """
    # Базовый queryset для списка/создания.

    queryset = Role.objects.all().order_by("id")
    serializer_class = RoleSerializer

    # Ролевой доступ: только админ.
    permission_classes = [IsAdminRole]


class RoleDetailView(RetrieveUpdateDestroyAPIView):
    """
    /roles/<pk>
    - GET: получить роль
    - PUT/PATCH: обновить роль
    - DELETE: удалить роль

    Только admin.
    """
    queryset = Role.objects.all()
    serializer_class = RoleSerializer
    permission_classes = [IsAdminRole]


# Бизнес элементы
class ElementsView(ListCreateAPIView):
    """
    /elements
    - GET: список бизнес-элементов (объектов доступа)
    - POST: создать бизнес-элемент

    BusinessElement обычно соответствует "ресурсу" или "разделу", к которому применяются правила.
    """
    queryset = BusinessElement.objects.all().order_by("id")
    serializer_class = BusinessElementSerializer
    permission_classes = [IsAdminRole]


class ElementDetailView(RetrieveUpdateDestroyAPIView):
    """
    /elements/<pk>
    - GET: получить элемент
    - PUT/PATCH: обновить
    - DELETE: удалить
    """
    queryset = BusinessElement.objects.all()
    serializer_class = BusinessElementSerializer
    permission_classes = [IsAdminRole]


# Правила
class RulesView(ListCreateAPIView):
    """
    /rules
    - GET: список правил доступа (AccessRoleRule)
    - POST: создать правило доступа

    get_queryset переопределён, чтобы:
    1) подгружать связанные role и element одним запросом (select_related),
       иначе сериализатору для role_name/element_code пришлось бы делать N+1.
    2) поддержать фильтрацию через query params:
       - ?role=<id>
       - ?element=<id>
       - ?element_code=<code>
    """
    serializer_class = AccessRoleRuleSerializer
    permission_classes = [IsAdminRole]

    def get_queryset(self):
        # select_related("role", "element") делает JOIN и забирает связанные объекты сразу:
        # это уменьшает количество запросов к БД при сериализации списка.
        qs = AccessRoleRule.objects.select_related("role", "element").order_by("id")

        # Считываем параметры фильтра из URL:
        # пример: /rules?role=1&element_code=orders
        role_id = self.request.query_params.get("role")
        element_id = self.request.query_params.get("element")
        element_code = self.request.query_params.get("element_code")

        # Если параметр передан, сужаем выборку.
        # Примечание: query_params всегда строки; Django сам корректно обработает "1" как id.
        if role_id:
            qs = qs.filter(role_id=role_id)
        if element_id:
            qs = qs.filter(element_id=element_id)
        if element_code:
            qs = qs.filter(element__code=element_code)

        return qs


class RuleDetailView(RetrieveUpdateDestroyAPIView):
    """
    /rules/<pk>
    - GET: получить правило
    - PUT/PATCH: обновить правило
    - DELETE: удалить правило

    select_related тут тоже полезен, чтобы сразу подтянуть role/element
    (опять же для role_name/element_code в сериализаторе).
    """
    queryset = AccessRoleRule.objects.select_related("role", "element")
    serializer_class = AccessRoleRuleSerializer
    permission_classes = [IsAdminRole]