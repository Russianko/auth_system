from django.test import TestCase
from rest_framework.test import APIClient

from access.models import Role, BusinessElement, AccessRoleRule
from accounts.serializers import RegisterSerializer


class AdminAPITests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin_role, _ = Role.objects.get_or_create(name="admin")
        cls.user_role, _ = Role.objects.get_or_create(name="user")

        users_el, _ = BusinessElement.objects.get_or_create(
            code="users", defaults={"description": "Users / Profile"}
        )

        # admin: всё
        AccessRoleRule.objects.update_or_create(
            role=cls.admin_role,
            element=users_el,
            defaults={
                "read_permission": True,
                "read_all_permission": True,
                "create_permission": True,
                "update_permission": True,
                "update_all_permission": True,
                "delete_permission": True,
                "delete_all_permission": True,
            },
        )

        # user: read+update+delete (только себя)
        AccessRoleRule.objects.update_or_create(
            role=cls.user_role,
            element=users_el,
            defaults={
                "read_permission": True,
                "read_all_permission": False,
                "create_permission": False,
                "update_permission": True,
                "update_all_permission": False,
                "delete_permission": True,
                "delete_all_permission": False,
            },
        )

        cls.admin_user = cls._reg("admin_api@example.com", "12345678")
        cls.admin_user.role = cls.admin_role
        cls.admin_user.save()

        cls.user = cls._reg("user_api@example.com", "12345678")
        cls.user.role = cls.user_role
        cls.user.save()

    @classmethod
    def _reg(cls, email, password):
        s = RegisterSerializer(
            data={
                "email": email,
                "first_name": "Api",
                "last_name": "User",
                "patronymic": "",
                "password": password,
                "password_repeat": password,
            }
        )
        s.is_valid(raise_exception=True)
        return s.save()

    def setUp(self):
        self.client = APIClient()

    def _login_access(self, email: str, password: str) -> str:
        resp = self.client.post(
            "/api/login",
            {"email": email, "password": password},
            format="json",
        )
        self.assertEqual(resp.status_code, 200, f"Login failed: {resp.status_code} {resp.data}")
        return resp.data["access"]

    def _auth(self, access: str):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")

    def test_access_roles_requires_admin_role(self):
        access_user = self._login_access("user_api@example.com", "12345678")
        self._auth(access_user)
        resp = self.client.get("/api/access/roles")
        self.assertEqual(resp.status_code, 403)

        self.client.credentials()  # reset
        access_admin = self._login_access("admin_api@example.com", "12345678")
        self._auth(access_admin)
        resp = self.client.get("/api/access/roles")
        self.assertEqual(resp.status_code, 200)

    def test_soft_delete_me_disables_login(self):
        access = self._login_access("user_api@example.com", "12345678")
        self._auth(access)

        resp = self.client.delete("/api/me")
        self.assertEqual(resp.status_code, 204)

        self.client.credentials()
        resp2 = self.client.post(
            "/api/login",
            {"email": "user_api@example.com", "password": "12345678"},
            format="json",
        )
        self.assertNotEqual(resp2.status_code, 200)