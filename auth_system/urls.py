from django.contrib import admin
from django.urls import path, include


urlpatterns = [
    path("api/", include("accounts.urls")),
    path("api/access/", include("access.urls")),
    path("api/mock/", include("mock.urls")),
]
