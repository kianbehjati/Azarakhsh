from django.db.models.signals import pre_save
from django.dispatch import receiver

from core.audit.models import AuditLog


@receiver(pre_save, sender=AuditLog)
def actor_role_snapshot_handler(sender, **kwargs):
    instance: AuditLog = kwargs["instance"]
    if not instance.actor_role_snapshot:
        instance.actor_role_snapshot = instance.actor.role
