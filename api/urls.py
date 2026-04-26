from django.urls import path

from . import views


urlpatterns = [
    path("register/", views.register_view, name="register"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("users/", views.users_view, name="users"),
    path("details/", views.details_view, name="details"),
    path("details/<int:detail_id>/", views.detail_delete_view, name="detail-delete"),
]
