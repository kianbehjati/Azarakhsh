import uuid

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from core.users.models import UserRole


class AuditLog(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="audit_logs",
    )
    actor_role_snapshot = models.CharField(
        _("Actor role snapshot"),
        max_length=32,
        choices=UserRole.choices,
    )
    action = models.CharField(_("Action"), max_length=100)
    entity_type = models.CharField(_("Entity type"), max_length=100)
    entity_id = models.UUIDField(_("Entity ID"))
    metadata = models.JSONField(_("Metadata"), default=dict, blank=True)
    created_at = models.DateTimeField(_("Created at"), auto_now_add=True)

    class Meta:
        verbose_name = _("audit log")
        verbose_name_plural = _("audit logs")
        ordering = ["-created_at"]
        indexes = [
            models.Index(
                fields=["entity_type", "entity_id", "-created_at"],
                name="audit_entity_timeline_idx",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.action} {self.entity_type}:{self.entity_id}"
