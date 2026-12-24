from django.urls import path

from core.vehicles.api.views import VehicleDetailAPIView
from core.vehicles.api.views import VehicleListAPIView

urlpatterns = [
    path("vehicles", VehicleListAPIView.as_view(), name="vehicle-list"),
    path(
        "vehicles/<uuid:vehicle_id>",
        VehicleDetailAPIView.as_view(),
        name="vehicle-detail",
    ),
]
