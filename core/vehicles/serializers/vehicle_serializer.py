from rest_framework import serializers

from core.vehicles.models import VehicleBrand
from core.vehicles.models import VehicleImage
from core.vehicles.models import VehicleModel
from core.vehicles.models import VehicleVariant


class VehicleBrandSerializer(serializers.ModelSerializer):
    class Meta:
        model = VehicleBrand
        fields = ("id", "name", "slug", "logo_key")
        read_only_fields = fields


class VehicleImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = VehicleImage
        fields = ("id", "storage_key", "sort_order", "is_primary")
        read_only_fields = fields


class VehicleVariantSerializer(serializers.ModelSerializer):
    images = VehicleImageSerializer(many=True, read_only=True)

    class Meta:
        model = VehicleVariant
        fields = ("id", "name", "description", "specifications", "images")
        read_only_fields = fields


class VehicleModelSerializer(serializers.ModelSerializer):
    brand = VehicleBrandSerializer(read_only=True)
    variants = VehicleVariantSerializer(many=True, read_only=True)

    class Meta:
        model = VehicleModel
        fields = ("id", "name", "slug", "brand", "variants")
        read_only_fields = fields
