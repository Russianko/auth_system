from django.urls import path

from access.views_api import (
    RolesView, RoleDetailView,
    ElementsView, ElementDetailView,
    RulesView, RuleDetailView,
)

# URL-конфигурация API для модуля access (RBAC).

# Описание "коллекций" и "детальные" эндпоинты:
# - /roles        -> список ролей (GET) + создание (POST)
# - /roles/<pk>   -> конкретная роль (GET/PUT/PATCH/DELETE)
#
# - /elements     -> список бизнес-элементов (GET) + создание (POST)
# - /elements/<pk>-> конкретный элемент (GET/PUT/PATCH/DELETE)
#
# - /rules        -> список правил доступа (GET) + создание (POST)
# - /rules/<pk>   -> конкретное правило (GET/PUT/PATCH/DELETE)

urlpatterns = [
    # Роли
    path("roles", RolesView.as_view()),
    path("roles/<int:pk>", RoleDetailView.as_view()),

    # Бизнес элементы
    path("elements", ElementsView.as_view()),
    path("elements/<int:pk>", ElementDetailView.as_view()),

    # Права доступа
    path("rules", RulesView.as_view()),
    path("rules/<int:pk>", RuleDetailView.as_view()),
]