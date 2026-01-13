from django.test import TestCase
from rest_framework.test import APIClient

from access.models import Role, BusinessElement, AccessRoleRule
from accounts.models import User
from accounts.serializers import RegisterSerializer


class MockRBACTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        # --- roles ---
        cls.admin_role, _ = Role.objects.get_or_create(name="admin")
        cls.user_role, _ = Role.objects.get_or_create(name="user")

        # --- elements ---
        cls.orders_el, _ = BusinessElement.objects.get_or_create(
            code="orders", defaults={"description": "Mock orders"}
        )
        cls.products_el, _ = BusinessElement.objects.get_or_create(
            code="products", defaults={"description": "Mock products"}
        )
        cls.shops_el, _ = BusinessElement.objects.get_or_create(
            code="shops", defaults={"description": "Mock shops"}
        )

        # --- rules ---
        full = dict(
            read_permission=True,
            read_all_permission=True,
            create_permission=True,
            update_permission=True,
            update_all_permission=True,
            delete_permission=True,
            delete_all_permission=True,
        )
        ro = dict(
            read_permission=True,
            read_all_permission=False,
            create_permission=False,
            update_permission=False,
            update_all_permission=False,
            delete_permission=False,
            delete_all_permission=False,
        )

        for el in [cls.orders_el, cls.products_el, cls.shops_el]:
            AccessRoleRule.objects.update_or_create(
                role=cls.admin_role, element=el, defaults=full
            )
            AccessRoleRule.objects.update_or_create(
                role=cls.user_role, element=el, defaults=ro
            )

        # --- users (через RegisterSerializer, чтобы пароль хранился корректно) ---
        cls.admin_user = cls._register_user(
            email="admin_test@example.com",
            password="12345678",
        )
        cls.admin_user.role = cls.admin_role
        cls.admin_user.save()

        cls.normal_user = cls._register_user(
            email="user_test@example.com",
            password="12345678",
        )
        cls.normal_user.role = cls.user_role
        cls.normal_user.save()

    @classmethod
    def _register_user(cls, email: str, password: str) -> User:
        s = RegisterSerializer(
            data={
                "email": email,
                "first_name": "Test",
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
        self.assertEqual(
            resp.status_code, 200, f"Login failed: {resp.status_code} {resp.data}"
        )
        return resp.data["access"]

    def _auth(self, access: str):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")

    # ---------- Tests ----------

    def test_mock_orders_unauthenticated_returns_401(self):
        resp = self.client.get("/api/mock/orders")
        self.assertEqual(resp.status_code, 401)

    def test_mock_orders_user_can_read_but_cannot_create(self):
        access = self._login_access("user_test@example.com", "12345678")
        self._auth(access)

        resp_get = self.client.get("/api/mock/orders")
        self.assertEqual(resp_get.status_code, 200)

        resp_post = self.client.post("/api/mock/orders", {"x": 1}, format="json")
        self.assertEqual(resp_post.status_code, 403)

    def test_mock_orders_admin_can_read_and_create(self):
        access = self._login_access("admin_test@example.com", "12345678")
        self._auth(access)

        resp_get = self.client.get("/api/mock/orders")
        self.assertEqual(resp_get.status_code, 200)

        resp_post = self.client.post("/api/mock/orders", {"x": 1}, format="json")
        self.assertEqual(resp_post.status_code, 201)

    def test_mock_products_admin_ok(self):
        access = self._login_access("admin_test@example.com", "12345678")
        self._auth(access)
        resp = self.client.get("/api/mock/products")
        self.assertEqual(resp.status_code, 200)

    def test_mock_shops_user_ok_readonly(self):
        access = self._login_access("user_test@example.com", "12345678")
        self._auth(access)
        resp = self.client.get("/api/mock/shops")
        self.assertEqual(resp.status_code, 200)

