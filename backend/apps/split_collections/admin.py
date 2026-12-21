from django.contrib import admin
from .models import SplitCollection, SplitParticipant


class SplitParticipantInline(admin.TabularInline):
    model = SplitParticipant
    extra = 0


@admin.register(SplitCollection)
class SplitCollectionAdmin(admin.ModelAdmin):
    list_display = ("title", "total_amount", "date", "user")
    search_fields = ("title", "user__email")
    inlines = [SplitParticipantInline]

