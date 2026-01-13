from django.urls import path
from mock.views import OrdersMockView, ProductsMockView, ShopsMockView

urlpatterns = [
    path("orders", OrdersMockView.as_view()),
    path("products", ProductsMockView.as_view()),
    path("shops", ShopsMockView.as_view()),
]