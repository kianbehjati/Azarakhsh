import uuid

from django.contrib.auth import get_user_model

from core.audit.models import AuditLog
from core.audit.services import create_auditlog
from core.users.models import UserRole

User = get_user_model()


class TestAuditServices:
    def test_user_role_freezing_at_creation(self, db):
        user = User.objects.create(mobile="+989998887766", role=UserRole.SYSTEM_ADMIN)
        audit = AuditLog.objects.create(
            actor=user,
            action="Create User",
            entity_type="User",
            entity_id=uuid.uuid4(),
        )
        user.role = UserRole.CUSTOMER
        user.save()
        assert audit.actor_role_snapshot == UserRole.SYSTEM_ADMIN

    def test_audit_creation(self, db):
        user = User.objects.create(mobile="+989998887766", role=UserRole.SYSTEM_ADMIN)

        audit = create_auditlog(
            actor=user, action="Create User", entity_type="User", entity_id=uuid.uuid4()
        )

        assert audit.actor == user
        assert audit.entity_type == "User"
        assert audit.created_at is not None
        assert audit.actor.role == audit.actor_role_snapshot
