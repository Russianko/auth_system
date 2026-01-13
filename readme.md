# Auth + RBAC (ТЗ)

Проект реализует:
- регистрацию/логин/логаут/обновление профиля/soft-delete пользователя
- авторизацию по ролям (RBAC) на основе `Role → BusinessElement → AccessRoleRule`
- демонстрационные (mock) бизнес-эндпоинты `orders/products/shops`
- админское API для управления ролями/элементами/правилами

## Стек
- Django + DRF
- PostgreSQL (через Docker)

---

## Быстрый старт (PostgreSQL через Docker)

### 1) Поднять БД
В корне проекта есть `docker-compose.yml`:

```bash
docker compose up -d

Установить зависимости

pip install -r requirements.txt
# или минимум:
pip install "psycopg[binary]" djangorestframework

Миграции
python manage.py migrate


Заполнить демо-данными (roles/elements/rules/users)

python manage.py seed_demo


Запуск сервера

python manage.py runserver


Модель доступа (RBAC)
Таблицы

Role — роли пользователей (например: admin, user)

BusinessElement — бизнес-элементы (например: users, orders, products, shops)

AccessRoleRule — правила доступа роли к бизнес-элементу

AccessRoleRule содержит набор CRUD-пермишенов:

read_permission, read_all_permission

create_permission

update_permission, update_all_permission

delete_permission, delete_all_permission

Статусы доступа

401 Unauthorized — пользователь не определён (нет/невалидный токен)

403 Forbidden — пользователь определён, но нет прав на действие

200/201/204 — доступ разрешён


Эндпоинты API
Auth (JWT)

POST /api/auth/register — регистрация

POST /api/auth/login — логин (access+refresh)

POST /api/auth/refresh — обновление access по refresh

POST /api/auth/logout — logout по refresh (ревок токена)

GET /api/auth/me — профиль

PATCH /api/auth/me — обновление профиля

DELETE /api/auth/me — soft-delete (is_active=False)

Admin API (RBAC управление) — только роль admin

GET/POST /api/access/roles

GET/PATCH/DELETE /api/access/roles/<id>

GET/POST /api/access/elements

GET/PATCH/DELETE /api/access/elements/<id>

GET/POST /api/access/rules

GET/PATCH/DELETE /api/access/rules/<id>

Фильтры:

/api/access/rules?role=<role_id>

/api/access/rules?element=<element_id>

/api/access/rules?element_code=users

Mock business endpoints (демонстрация 401/403/200)

GET/POST /api/mock/orders

GET/POST /api/mock/products

GET/POST /api/mock/shops


Демо пользователи (seed_demo)

Команда python manage.py seed_demo создаёт:

admin@example.com / 12345678 (роль admin)

user@example.com / 12345678 (роль user)


Примеры запросов (curl)

1) Логин

curl -X POST http://127.0.0.1:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@example.com","password":"12345678"}'


Запрос с токеном

curl http://127.0.0.1:8000/api/auth/me \
  -H "Authorization: Bearer <ACCESS>"


Демонстрация 401/403/200

curl http://127.0.0.1:8000/api/mock/orders

с токеном, но без прав:

curl http://127.0.0.1:8000/api/mock/orders \
  -H "Authorization: Bearer <ACCESS_USER>"
# -> 403 (если у роли нет read_permission на orders)


с токеном и правами:

curl http://127.0.0.1:8000/api/mock/orders \
  -H "Authorization: Bearer <ACCESS_ADMIN>"