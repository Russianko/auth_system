from django.urls import path
from accounts.views import RegisterView, LoginView, LogoutView, MeView, RefreshView
from django.urls import path, include


urlpatterns = [
    path("register", RegisterView.as_view()),
    path("login", LoginView.as_view()),
    path("refresh", RefreshView.as_view()),
    path("logout", LogoutView.as_view()),
    path("me", MeView.as_view()),
    path("api/access/", include("access.urls")),
    path("api/mock/", include("mock.urls")),
]
