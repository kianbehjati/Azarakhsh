from rest_framework import serializers
from rest_framework.exceptions import NotFound

from core.vehicles.models import VehicleBrand
from core.vehicles.models import VehicleModel


class VehicleBrandCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = VehicleBrand
        exclude = ["id"]


class VehicleModelCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = VehicleModel
        exclude = ["id"]


class VehiclePatchSerializer(serializers.ModelSerializer):
    class Meta:
        model = VehicleModel
        exclude = ["id"]


def create_vehicle_brand(data):
    data = data.copy()
    if "is_active" not in data:
        data["is_active"] = True

    serializer = VehicleBrandCreateSerializer(data=data)
    serializer.is_valid(raise_exception=True)
    serializer.save()
    return serializer.data


def create_vehicle_model(data):
    data = data.copy()
    if "is_active" not in data:
        data["is_active"] = True

    serializer = VehicleModelCreateSerializer(data=data)
    serializer.is_valid(raise_exception=True)
    serializer.save()
    return serializer.data


def update_vehicle_model(vehicle_id, data):
    try:
        vehicle = VehicleModel.objects.get(id=vehicle_id)
    except VehicleModel.DoesNotExist:
        raise NotFound from None

    serializer = VehiclePatchSerializer(
        vehicle,
        data=data,
        partial=True,
    )
    serializer.is_valid(raise_exception=True)
    serializer.save()
    return serializer.data
