from django.contrib import admin

from .models import Profile


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "role", "station", "barangay")
    list_filter = ("role", "station")
    search_fields = ("user__username", "full_name")