from django.contrib import admin
from .models import Vault, VaultContribution


@admin.register(Vault)
class VaultAdmin(admin.ModelAdmin):
    list_display = ("name", "current_allocated", "target_amount", "status", "user")
    list_filter = ("status",)
    search_fields = ("name", "user__email")


@admin.register(VaultContribution)
class VaultContributionAdmin(admin.ModelAdmin):
    list_display = ("vault", "amount", "note", "user", "created_at")
    search_fields = ("vault__name", "note", "user__email")

