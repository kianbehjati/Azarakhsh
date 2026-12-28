from django.urls import path

from core.vehicles.api.views import BrandCreateAPI
from core.vehicles.api.views import ModelsCreateAPI
from core.vehicles.api.views import VehicleDetailAPI
from core.vehicles.api.views import VehicleListAPI
from core.vehicles.api.views import VehiclePatchAPI

urlpatterns = [
    path("vehicles", VehicleListAPI.as_view(), name="vehicle-list"),
    path(
        "vehicles/<uuid:vehicle_id>",
        VehicleDetailAPI.as_view(),
        name="vehicle-detail",
    ),
    path("admin/brand", BrandCreateAPI.as_view(), name="brand-create"),
    path("admin/models", ModelsCreateAPI.as_view(), name="models-create"),
    path(
        "admin/vehicles/<uuid:vehicle_id>",
        VehiclePatchAPI.as_view(),
        name="vehicle-patch",
    ),
]
