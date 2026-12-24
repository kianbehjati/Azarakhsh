from django.urls import path

from core.vehicles.api.views import VehicleListAPIView

urlpatterns = [
    path("vehicles", VehicleListAPIView.as_view(), name="vehicle-list"),
]
