import uuid

from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from core.vehicles.models import VehicleVariant


class OfferStatus(models.TextChoices):
    DRAFT = "DRAFT", _("Draft")
    ACTIVE = "ACTIVE", _("Active")
    PAUSED = "PAUSED", _("Paused")
    CLOSED = "CLOSED", _("Closed")


class ReservationStatus(models.TextChoices):
    RESERVED = "RESERVED", _("Reserved")
    COMMITTED = "COMMITTED", _("Committed")
    RELEASED = "RELEASED", _("Released")


class VehicleOffer(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    variant = models.ForeignKey(
        VehicleVariant,
        on_delete=models.PROTECT,
        related_name="offers",
    )
    title = models.CharField(_("Title"), max_length=255)
    total_quantity = models.PositiveIntegerField(_("Total quantity"))
    status = models.CharField(
        _("Status"),
        max_length=32,
        choices=OfferStatus,
        default=OfferStatus.DRAFT,
        db_index=True,
    )
    starts_at = models.DateTimeField(_("Starts at"))
    ends_at = models.DateTimeField(_("Ends at"))
    created_at = models.DateTimeField(_("Created at"), auto_now_add=True)

    class Meta:
        verbose_name = _("vehicle offer")
        verbose_name_plural = _("vehicle offers")
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=Q(total_quantity__gte=0),
                name="offer_total_quantity_non_negative",
            ),
            models.CheckConstraint(
                condition=Q(starts_at__lt=models.F("ends_at")),
                name="offer_valid_window",
            ),
        ]

    def __str__(self) -> str:
        return self.title


class InventoryReservation(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    offer = models.ForeignKey(
        VehicleOffer,
        on_delete=models.PROTECT,
        related_name="reservations",
    )
    order_id = models.UUIDField(_("Order ID"), unique=True)
    quantity = models.PositiveIntegerField(_("Quantity"))
    status = models.CharField(
        _("Status"),
        max_length=32,
        choices=ReservationStatus,
        default=ReservationStatus.RESERVED,
        db_index=True,
    )
    expires_at = models.DateTimeField(_("Expires at"), null=True, blank=True)
    created_at = models.DateTimeField(_("Created at"), auto_now_add=True)

    class Meta:
        verbose_name = _("inventory reservation")
        verbose_name_plural = _("inventory reservations")
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=Q(quantity__gt=0),
                name="reservation_quantity_positive",
            ),
        ]
        indexes = [
            models.Index(
                fields=["offer", "status"],
                name="reservation_offer_status_idx",
            ),
            models.Index(
                fields=["status", "expires_at"],
                name="reservation_expiry_idx",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.offer_id} / {self.order_id} ({self.quantity})"
