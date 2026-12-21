from django.contrib import admin
from .models import Person, Role


@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):
    list_display = ("name", "user", "created_at")
    search_fields = ("name", "user__email")


@admin.register(Person)
class PersonAdmin(admin.ModelAdmin):
    list_display = ("name", "role", "phone", "email", "group", "user", "created_at")
    list_filter = ("role", "group")
    search_fields = ("name", "company_name", "phone", "email", "user__email")

