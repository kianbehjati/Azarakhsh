import json
import re
import uuid

from django.contrib.auth import get_user_model
from django.core.serializers.json import DjangoJSONEncoder

from core.audit.models import AuditLog

User = get_user_model()

_MAX_CHAR_FIELD_LENGTH = 100
_REQUIRED_FIELDS = ("action", "entity_type", "entity_id")
REDACTED_VALUE = "********"

_KEY_SPLIT_RE = re.compile(r"[^a-zA-Z0-9]+|(?<=[a-z0-9])(?=[A-Z])")

# Qualifiers that describe metadata *about* a value rather than the value itself,
# e.g. "token_count" or "card_type".
_NON_SENSITIVE_KEY_QUALIFIERS = frozenset(
    {
        "count",
        "enabled",
        "length",
        "limit",
        "max",
        "min",
        "size",
        "status",
        "ttl",
        "type",
    }
)

_SENSITIVE_KEY_TOKENS = frozenset(
    {
        "authorization",
        "card",
        "cardholder",
        "cardnumber",
        "cookie",
        "cookies",
        "credential",
        "credentials",
        "creditcard",
        "cvc",
        "cvv",
        "iban",
        "mobile",
        "mobiles",
        "pan",
        "passphrase",
        "passwd",
        "password",
        "passwords",
        "phone",
        "phones",
        "pwd",
        "secret",
        "secrets",
        "session",
        "sessions",
        "telephone",
        "token",
        "tokens",
    }
)

_SENSITIVE_KEY_PHRASES = frozenset({"apikey", "privatekey"})


def _split_key(key: object) -> tuple[str, ...]:
    return tuple(
        token.lower() for token in _KEY_SPLIT_RE.split(str(key)) if token.strip()
    )


def _is_sensitive_key(key: object) -> bool:
    tokens = _split_key(key)
    if not tokens or tokens[-1] in _NON_SENSITIVE_KEY_QUALIFIERS:
        return False

    if any(token in _SENSITIVE_KEY_TOKENS for token in tokens):
        return True

    joined = "".join(tokens)
    return any(phrase in joined for phrase in _SENSITIVE_KEY_PHRASES)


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


def _redact_metadata(value: object) -> object:
    if isinstance(value, dict):
        return {
            key: (REDACTED_VALUE if _is_sensitive_key(key) else _redact_metadata(item))
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [_redact_metadata(item) for item in value]
    return value


def create_auditlog(*, actor: User | None = None, **kwargs) -> AuditLog:
    if actor is not None:
        kwargs["actor_role_snapshot"] = actor.role
        if actor.pk is None:
            msg = "actor must be saved before creating an audit log"
            raise ValueError(msg)
        actor = User.objects.filter(pk=actor.pk).first()
    else:
        kwargs["actor_role_snapshot"] = "System"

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

    kwargs["metadata"] = _redact_metadata(_normalize_metadata(kwargs.get("metadata")))

    return AuditLog.objects.create(actor=actor, **kwargs)
