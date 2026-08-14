from django.contrib import admin
from .models import AuditLog


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = (
        "timestamp",
        "user",
        "username",
        "email",
        "action",
        "app_label",
        "model_name",
        "object_id",
        "status_code",
    )

    list_filter = ("action", "app_label", "model_name")
    search_fields = ("username", "email", "object_id", "path")
    date_hierarchy = "timestamp"

    def get_readonly_fields(self, request, obj=None):
        """Make all concrete model fields readonly in the admin."""
        return [f.name for f in self.model._meta.fields]
