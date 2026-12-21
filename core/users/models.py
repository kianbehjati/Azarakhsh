import uuid

from django.conf import settings
from django.contrib.auth.base_user import AbstractBaseUser
from django.contrib.auth.base_user import BaseUserManager
from django.contrib.auth.models import PermissionsMixin
from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from .validators import validate_iranian_mobile_number
from .validators import validate_iranian_national_id


class UserRole(models.TextChoices):
    CUSTOMER = "CUSTOMER", _("Customer")
    SALES_OPERATOR = "SALES_OPERATOR", _("Sales operator")
    SALES_MANAGER = "SALES_MANAGER", _("Sales manager")
    FINANCE_OPERATOR = "FINANCE_OPERATOR", _("Finance operator")
    SYSTEM_ADMIN = "SYSTEM_ADMIN", _("System admin")


class UserManager(BaseUserManager):
    def _create_user(self, mobile, password, **extra_fields):
        if not mobile:
            msg = "The mobile number must be set"
            raise ValueError(msg)
        user = self.model(mobile=mobile, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, mobile, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        return self._create_user(mobile, password, **extra_fields)

    def create_superuser(self, mobile, password=None, **extra_fields):
        extra_fields.setdefault("role", UserRole.SYSTEM_ADMIN)
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        if extra_fields.get("is_staff") is not True:
            msg = "Superuser must have is_staff=True."
            raise ValueError(msg)
        if extra_fields.get("is_superuser") is not True:
            msg = "Superuser must have is_superuser=True."
            raise ValueError(msg)
        return self._create_user(mobile, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    mobile = models.CharField(
        _("Mobile"),
        max_length=32,
        unique=True,
        validators=[validate_iranian_mobile_number],
    )
    role = models.CharField(
        _("Role"),
        max_length=32,
        choices=UserRole,
        default=UserRole.CUSTOMER,
        db_index=True,
    )
    is_staff = models.BooleanField(_("Staff status"), default=False)
    is_active = models.BooleanField(_("Active"), default=True)
    created_at = models.DateTimeField(_("Created at"), auto_now_add=True)

    objects = UserManager()

    USERNAME_FIELD = "mobile"
    REQUIRED_FIELDS = []

    class Meta:
        verbose_name = _("user")
        verbose_name_plural = _("users")

    def __str__(self) -> str:
        return self.mobile

    def save(self, *args, **kwargs):
        validate_iranian_mobile_number(self.mobile)
        super().save(*args, **kwargs)


class Customer(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="customer",
    )
    first_name = models.CharField(_("First name"), max_length=150)
    last_name = models.CharField(_("Last name"), max_length=150)
    national_id = models.CharField(  # noqa: DJ001
        _("National ID"),
        max_length=32,
        null=True,
        blank=True,
        validators=[validate_iranian_national_id],
    )
    mobile = models.CharField(_("Mobile"), max_length=32, db_index=True)
    created_at = models.DateTimeField(_("Created at"), auto_now_add=True)

    class Meta:
        verbose_name = _("customer")
        verbose_name_plural = _("customers")
        constraints = [
            models.UniqueConstraint(
                fields=["national_id"],
                condition=Q(national_id__isnull=False),
                name="customer_national_id_unique",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.first_name} {self.last_name}".strip() or self.mobile

    def save(self, *args, **kwargs):
        if self.national_id:
            validate_iranian_national_id(self.national_id)
        super().save(*args, **kwargs)
