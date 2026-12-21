from django.apps import AppConfig
from django.utils.translation import gettext_lazy as _


class VehiclesConfig(AppConfig):
    name = "core.vehicles"
    verbose_name = _("Vehicles")
