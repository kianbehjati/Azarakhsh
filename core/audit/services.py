import json
import uuid

from django.contrib.auth import get_user_model
from django.core.serializers.json import DjangoJSONEncoder

from core.audit.models import AuditLog

User = get_user_model()

_MAX_CHAR_FIELD_LENGTH = 100
_REQUIRED_FIELDS = ("action", "entity_type", "entity_id")


class _AuditJSONEncoder(DjangoJSONEncoder):
    def default(self, o: object) -> object:
        try:
            return super().default(o)
        except TypeError:
            return str(o)


def _normalize_metadata(metadata: dict | None) -> dict:
    if not metadata:
        return {}
    return json.loads(json.dumps(metadata, cls=_AuditJSONEncoder))


def create_auditlog(*, actor: User | None = None, **kwargs) -> AuditLog:
    if actor is not None:
        if actor.pk is None:
            msg = "actor must be saved before creating an audit log"
            raise ValueError(msg)
        actor = User.objects.filter(pk=actor.pk).first()

    for field_name in _REQUIRED_FIELDS:
        if kwargs.get(field_name) in (None, ""):
            msg = f"{field_name} is required to create an audit log"
            raise ValueError(msg)

    for field_name in ("action", "entity_type"):
        kwargs[field_name] = str(kwargs[field_name])[:_MAX_CHAR_FIELD_LENGTH]

    entity_id = kwargs["entity_id"]
    if not isinstance(entity_id, uuid.UUID):
        try:
            kwargs["entity_id"] = uuid.UUID(str(entity_id))
        except (ValueError, AttributeError, TypeError) as exc:
            msg = f"Invalid entity_id: {entity_id!r}"
            raise ValueError(msg) from exc

    kwargs["metadata"] = _normalize_metadata(kwargs.get("metadata"))

    return AuditLog.objects.create(actor=actor, **kwargs)
