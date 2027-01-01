import copy
import uuid

import pytest
from django.contrib.auth import get_user_model

from core.audit.services import create_auditlog
from core.users.models import UserRole

User = get_user_model()
REDACTED_SECRET = "********"  # noqa: S105


class TestAuditServices:
    def test_user_role_freezing_at_creation(self, db, system_admin_user: User):
        audit = create_auditlog(
            actor=system_admin_user,
            action="Create User",
            entity_type="User",
            entity_id=uuid.uuid4(),
        )
        system_admin_user.role = UserRole.CUSTOMER
        system_admin_user.save()
        assert audit.actor_role_snapshot == UserRole.SYSTEM_ADMIN

    def test_audit_creation(self, db, system_admin_user: User):

        audit = create_auditlog(
            actor=system_admin_user,
            action="Create User",
            entity_type="User",
            entity_id=uuid.uuid4(),
        )

        assert audit.actor == system_admin_user
        assert audit.entity_type == "User"
        assert audit.created_at is not None
        assert audit.actor.role == audit.actor_role_snapshot

    def test_system_actions_actor_is_null(self, db):
        audit = create_auditlog(
            action="Create User", entity_id=uuid.uuid4(), entity_type="User"
        )
        assert audit.actor is None
        assert audit.actor_role_snapshot.lower() == "system"

    def test_redaction_of_sensetive_logs(self, db, system_admin_user: User):
        sensetive_metadata = {
            "password": "test@test",
            "card": "0000 0000 0000 0000",
            "secret": "ZXCDFddfqq2@asd#124",
            "phone": "+989998887766",
        }
        audit = create_auditlog(
            actor=system_admin_user,
            action="Create User",
            entity_type="User",
            entity_id=uuid.uuid4(),
            metadata=sensetive_metadata,
        )
        assert audit.metadata["password"] == REDACTED_SECRET
        assert audit.metadata["card"] == REDACTED_SECRET
        assert audit.metadata["secret"] == REDACTED_SECRET
        assert audit.metadata["phone"] == REDACTED_SECRET

    @pytest.mark.parametrize(
        "key",
        [
            "Password",
            "access_token",
            "refreshToken",
            "api_key",
            "credit_card_number",
            "cvv",
            "authorization",
            "phoneNumber",
        ],
    )
    def test_redaction_of_sensitive_key_variants(
        self, db, system_admin_user: User, key: str
    ):
        audit = create_auditlog(
            actor=system_admin_user,
            action="Create User",
            entity_type="User",
            entity_id=uuid.uuid4(),
            metadata={key: "sensitive-value"},
        )
        assert audit.metadata[key] == REDACTED_SECRET

    def test_redaction_is_applied_recursively(self, db, system_admin_user: User):
        metadata = {
            "user": {
                "password": "test@test",
                "name": "Kian",
                "profile": {"phone": "+989998887766"},
            },
            "events": [
                {"token": "abc123", "action": "login"},
                {"card_number": "0000 0000 0000 0000"},
            ],
        }
        original_metadata = copy.deepcopy(metadata)

        audit = create_auditlog(
            actor=system_admin_user,
            action="Create User",
            entity_type="User",
            entity_id=uuid.uuid4(),
            metadata=metadata,
        )

        assert audit.metadata == {
            "user": {
                "password": REDACTED_SECRET,
                "name": "Kian",
                "profile": {"phone": REDACTED_SECRET},
            },
            "events": [
                {"token": REDACTED_SECRET, "action": "login"},
                {"card_number": REDACTED_SECRET},
            ],
        }
        assert metadata == original_metadata

    def test_redaction_applies_to_non_string_values(self, db, system_admin_user: User):
        audit = create_auditlog(
            actor=system_admin_user,
            action="Create User",
            entity_type="User",
            entity_id=uuid.uuid4(),
            metadata={"password": None, "card": 1234},
        )
        assert audit.metadata == {
            "password": REDACTED_SECRET,
            "card": REDACTED_SECRET,
        }

    def test_non_sensitive_metadata_is_preserved(self, db, system_admin_user: User):
        metadata = {
            "token_count": 5,
            "card_type": "visa",
            "token_type": "bearer",
            "user_id": str(uuid.uuid4()),
            "nested": {"note": "ok"},
        }

        audit = create_auditlog(
            actor=system_admin_user,
            action="Create User",
            entity_type="User",
            entity_id=uuid.uuid4(),
            metadata=metadata,
        )

        assert audit.metadata == metadata
