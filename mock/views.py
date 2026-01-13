from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from access.permissions import HasElementPermissionByMethod


class MockBaseView(APIView):
    permission_classes = [IsAuthenticated, HasElementPermissionByMethod]
    element_code = None  # переопределяем в наследниках

    def get_payload(self):
        return {"items": []}

    def get(self, request):
        return Response(self.get_payload())

    def post(self, request):
        # просто имитируем создание
        return Response(
            {"created": True, "input": request.data},
            status=201
        )


class OrdersMockView(MockBaseView):
    element_code = "orders"

    def get_payload(self):
        return {
            "items": [
                {"id": 101, "status": "new", "total": 1290},
                {"id": 102, "status": "paid", "total": 4990},
            ]
        }


class ProductsMockView(MockBaseView):
    element_code = "products"

    def get_payload(self):
        return {
            "items": [
                {"id": 201, "title": "Keyboard", "price": 3500},
                {"id": 202, "title": "Mouse", "price": 1200},
            ]
        }


class ShopsMockView(MockBaseView):
    element_code = "shops"

    def get_payload(self):
        return {
            "items": [
                {"id": 301, "title": "Sochi Mall"},
                {"id": 302, "title": "Central Market"},
            ]
        }