from django.core.management.base import BaseCommand
from django.db import transaction

from access.models import Role, BusinessElement, AccessRoleRule
from accounts.models import User


class Command(BaseCommand):
    help = "Seed demo RBAC data: roles, elements, rules, demo users."

    @transaction.atomic
    def handle(self, *args, **options):
        # ---- Roles ----
        admin_role, _ = Role.objects.get_or_create(name="admin")
        user_role, _ = Role.objects.get_or_create(name="user")

        # ---- Elements ----
        elements = [
            ("users", "Users / Profile endpoints"),
            ("orders", "Mock orders"),
            ("products", "Mock products"),
            ("shops", "Mock shops"),
        ]
        element_map = {}
        for code, desc in elements:
            el, _ = BusinessElement.objects.get_or_create(
                code=code,
                defaults={"description": desc},
            )
            element_map[code] = el

        # ---- Rules (admin: full CRUD, user: limited) ----
        def upsert_rule(role, element_code, **perms):
            AccessRoleRule.objects.update_or_create(
                role=role,
                element=element_map[element_code],
                defaults=perms,
            )

        full = dict(
            read_permission=True,
            read_all_permission=True,
            create_permission=True,
            update_permission=True,
            update_all_permission=True,
            delete_permission=True,
            delete_all_permission=True,
        )

        # admin: полный доступ ко всему демо
        for code in ["users", "orders", "products", "shops"]:
            upsert_rule(admin_role, code, **full)

        # user:
        # - users: можно читать и редактировать СВОЙ профиль (PATCH /me), но не всех
        upsert_rule(
            user_role, "users",
            read_permission=True,
            read_all_permission=False,
            create_permission=False,
            update_permission=True,
            update_all_permission=False,
            delete_permission=False,
            delete_all_permission=False,
        )

        # - orders/products/shops: только чтение
        ro = dict(
            read_permission=True,
            read_all_permission=False,
            create_permission=False,
            update_permission=False,
            update_all_permission=False,
            delete_permission=False,
            delete_all_permission=False,
        )
        for code in ["orders", "products", "shops"]:
            upsert_rule(user_role, code, **ro)

        # ---- Demo users ----
        # ВАЖНО: используем тот же механизм, что у твоей регистрации (если есть RegisterSerializer),
        # чтобы password_hash был корректный.
        created = {"admin": False, "user": False}

        try:
            from accounts.serializers import RegisterSerializer  # noqa
            # admin user
            if not User.objects.filter(email="admin@example.com").exists():
                s = RegisterSerializer(data={
                    "email": "admin@example.com",
                    "first_name": "Admin",
                    "last_name": "User",
                    "patronymic": "",
                    "password": "12345678",
                    "password_repeat": "12345678",
                })
                s.is_valid(raise_exception=True)
                u = s.save()
                u.role = admin_role
                u.save()
                created["admin"] = True

            # normal user
            if not User.objects.filter(email="user@example.com").exists():
                s = RegisterSerializer(data={
                    "email": "user@example.com",
                    "first_name": "Test",
                    "last_name": "User",
                    "patronymic": "",
                    "password": "12345678",
                    "password_repeat": "12345678",
                })
                s.is_valid(raise_exception=True)
                u = s.save()
                u.role = user_role
                u.save()
                created["user"] = True

        except Exception:
            # Фоллбек: если сериалайзер недоступен/изменён.
            # ВНИМАНИЕ: если твой LoginSerializer не использует django-хэширование,
            # то эти пользователи могут не логиниться, но RBAC/данные создадутся.
            if not User.objects.filter(email="admin@example.com").exists():
                User.objects.create(
                    email="admin@example.com",
                    first_name="Admin",
                    last_name="User",
                    patronymic="",
                    password_hash="12345678",
                    role=admin_role,
                    is_active=True,
                )
                created["admin"] = True

            if not User.objects.filter(email="user@example.com").exists():
                User.objects.create(
                    email="user@example.com",
                    first_name="Test",
                    last_name="User",
                    patronymic="",
                    password_hash="12345678",
                    role=user_role,
                    is_active=True,
                )
                created["user"] = True

        self.stdout.write(self.style.SUCCESS("Seed done ✅"))
        self.stdout.write(f"created admin: {created['admin']}, user: {created['user']}")
        self.stdout.write("login creds: admin@example.com / 12345678 ; user@example.com / 12345678")