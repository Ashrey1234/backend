from django.contrib import admin

from .models import UserDetail


@admin.register(UserDetail)
class UserDetailAdmin(admin.ModelAdmin):
    list_display = ("title", "user", "created_at")
    search_fields = ("title", "description", "user__email", "user__username")
    list_filter = ("created_at",)
