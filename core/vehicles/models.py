import uuid

from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _


class VehicleBrand(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(_("Name"), max_length=255)
    slug = models.SlugField(_("Slug"), max_length=255, unique=True)
    logo_key = models.CharField(_("Logo storage key"), max_length=512, blank=True)
    is_active = models.BooleanField(_("Active"), default=True)

    class Meta:
        verbose_name = _("vehicle brand")
        verbose_name_plural = _("vehicle brands")
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class VehicleModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    brand = models.ForeignKey(
        VehicleBrand,
        on_delete=models.PROTECT,
        related_name="vehicle_models",
    )
    name = models.CharField(_("Name"), max_length=255)
    slug = models.SlugField(_("Slug"), max_length=255)
    is_active = models.BooleanField(_("Active"), default=True)

    class Meta:
        verbose_name = _("vehicle model")
        verbose_name_plural = _("vehicle models")
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                fields=["brand", "slug"],
                name="vehicle_model_slug_per_brand",
            ),
        ]

    def __str__(self) -> str:
        return self.name


class VehicleVariant(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    model = models.ForeignKey(
        VehicleModel,
        on_delete=models.PROTECT,
        related_name="variants",
    )
    name = models.CharField(_("Name"), max_length=255)
    description = models.TextField(_("Description"), blank=True)
    specifications = models.JSONField(_("Specifications"), default=dict, blank=True)
    is_active = models.BooleanField(_("Active"), default=True)

    class Meta:
        verbose_name = _("vehicle variant")
        verbose_name_plural = _("vehicle variants")
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class VehicleImage(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    variant = models.ForeignKey(
        VehicleVariant,
        on_delete=models.CASCADE,
        related_name="images",
    )
    storage_key = models.CharField(_("Storage key"), max_length=512)
    sort_order = models.PositiveIntegerField(_("Sort order"), default=0)
    is_primary = models.BooleanField(_("Primary"), default=False)

    class Meta:
        verbose_name = _("vehicle image")
        verbose_name_plural = _("vehicle images")
        ordering = ["variant", "sort_order"]
        constraints = [
            models.UniqueConstraint(
                fields=["variant"],
                condition=Q(is_primary=True),
                name="vehicle_image_one_primary_per_variant",
            ),
        ]

    def __str__(self) -> str:
        return self.storage_key
