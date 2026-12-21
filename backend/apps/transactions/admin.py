from django.contrib import admin
from .models import Transaction


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ("type", "amount", "party", "date", "user")
    list_filter = ("type",)
    search_fields = ("notes", "party__name", "user__email")

