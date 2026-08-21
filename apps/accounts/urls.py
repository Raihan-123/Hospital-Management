from django.urls import path

from . import views

app_name = "accounts"

urlpatterns = [
    path("", views.HomeView.as_view(), name="home"),
    path("register/", views.RegisterView.as_view(), name="register"),
    path("login/", views.HospitalLoginView.as_view(), name="login"),
    path("logout/", views.logout_view, name="logout"),
]
