from django.urls import path

from . import manage_views
from .views import change_password, edit_profile, profile_view
from .views import change_password, profile_view

app_name = "user_profile"

urlpatterns = [
    path("", profile_view, name="profile"),
    path("users/", manage_views.manage_users, name="manage_users"),
    path("users/<int:pk>/edit/", manage_views.edit_user, name="edit_user"),
    path("users/<int:pk>/approve/", manage_views.approve_user, name="approve_user"),
    path("users/<int:pk>/reject/", manage_views.reject_user, name="reject_user"),
    path("password/", change_password, name="change_password"),
    path("edit/", edit_profile, name="edit_profile"),
]