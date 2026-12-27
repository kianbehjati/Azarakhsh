from rest_framework.permissions import BasePermission

from core.users.models import UserRole


class OnlyAdminAndSalesManager(BasePermission):
    """Only Users with SystemAdmin or SalesManager can perform this action"""

    def has_permission(self, request, view):
        if request.user:
            if request.user.role in [UserRole.SYSTEM_ADMIN, UserRole.SALES_MANAGER]:
                return True
        return False
