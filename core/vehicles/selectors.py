from django.db.models import Prefetch

from core.vehicles.models import VehicleImage
from core.vehicles.models import VehicleModel
from core.vehicles.models import VehicleVariant


def get_all_vehicles():
    images = VehicleImage.objects.order_by("sort_order", "id")
    variants = (
        VehicleVariant.objects.filter(is_active=True)
        .prefetch_related(Prefetch("images", queryset=images))
        .order_by("name", "id")
    )

    return (
        VehicleModel.objects.filter(is_active=True, brand__is_active=True)
        .select_related("brand")
        .prefetch_related(Prefetch("variants", queryset=variants))
        .order_by("name", "id")
    )


def get_vehicle_by_id(uuid):
    return VehicleModel.objects.filter(id=uuid)
