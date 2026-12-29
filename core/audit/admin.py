from django.contrib import admin

from core.audit.models import AuditLog


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = (
        "created_at",
        "action",
        "entity_type",
        "entity_id",
        "actor",
        "actor_role_snapshot",
    )
    list_filter = ("entity_type", "actor_role_snapshot")
    search_fields = ("action", "entity_type", "entity_id", "actor__mobile")
    readonly_fields = (
        "id",
        "actor",
        "actor_role_snapshot",
        "action",
        "entity_type",
        "entity_id",
        "metadata",
        "created_at",
    )
    list_select_related = ("actor",)
    date_hierarchy = "created_at"
    ordering = ("-created_at",)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
