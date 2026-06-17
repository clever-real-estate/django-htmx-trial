from django.contrib import admin

from .models import DuplicateMatch, Lead, RawLead, StatusChange


@admin.register(RawLead)
class RawLeadAdmin(admin.ModelAdmin):
    list_display = ("external_id", "email", "phone", "market", "source", "imported_at")
    search_fields = ("external_id", "email", "phone")
    list_filter = ("market", "source")
    readonly_fields = ("imported_at", "updated_at")


@admin.register(Lead)
class LeadAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "normalized_email",
        "normalized_phone",
        "normalized_postal",
        "status",
        "market",
        "source",
        "submitted_at",
    )
    list_filter = ("status", "market", "source")
    search_fields = (
        "normalized_email",
        "normalized_phone",
        "normalized_first_name",
        "normalized_last_name",
    )
    autocomplete_fields = ("raw",)
    readonly_fields = ("created_at", "updated_at")


@admin.register(StatusChange)
class StatusChangeAdmin(admin.ModelAdmin):
    list_display = ("lead", "from_status", "to_status", "changed_by", "changed_at")
    list_filter = ("to_status",)
    readonly_fields = ("changed_at",)


@admin.register(DuplicateMatch)
class DuplicateMatchAdmin(admin.ModelAdmin):
    list_display = ("lead_a", "lead_b", "signal", "created_at")
    list_filter = ("signal",)
