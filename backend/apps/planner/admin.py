from django.contrib import admin
from .models import PaymentPlan


@admin.register(PaymentPlan)
class PaymentPlanAdmin(admin.ModelAdmin):
    list_display = ("activity_type", "amount", "scheduled_date", "status", "party", "user")
    list_filter = ("activity_type", "status")
    search_fields = ("notes", "party__name", "user__email")

