from django.apps import AppConfig


class AuditConfig(AppConfig):
    name = "core.audit"

    def ready(self):
        from . import signals  # noqa: F401, PLC0415
