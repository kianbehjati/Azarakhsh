from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter
from drf_spectacular.utils import OpenApiResponse
from drf_spectacular.utils import extend_schema
from drf_spectacular.utils import inline_serializer
from rest_framework import serializers
from rest_framework.exceptions import NotFound
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from core.vehicles.models import VehicleModel
from core.vehicles.selectors import get_all_vehicles
from core.vehicles.selectors import get_vehicle_by_id
from core.vehicles.serializers.vehicle_serializer import VehicleModelSerializer


class VehiclePagination(PageNumberPagination):
    page_size = 20


class VehicleListAPIView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(
        operation_id="vehicles_list",
        tags=["vehicles"],
        summary="List vehicles",
        description=(
            "Return a paginated list of active vehicle models with their active "
            "brand, variants, and variant images."
        ),
        parameters=[
            OpenApiParameter(
                name="page",
                type=OpenApiTypes.INT,
                location=OpenApiParameter.QUERY,
                required=False,
                description="Page number.",
            ),
        ],
        responses={
            200: inline_serializer(
                name="PaginatedVehicleModelList",
                fields={
                    "count": serializers.IntegerField(),
                    "next": serializers.URLField(allow_null=True),
                    "previous": serializers.URLField(allow_null=True),
                    "results": VehicleModelSerializer(many=True),
                },
            ),
            404: OpenApiResponse(
                description="The requested page is invalid or out of range.",
            ),
        },
    )
    def get(self, request):
        paginator = VehiclePagination()
        page = paginator.paginate_queryset(get_all_vehicles(), request, view=self)
        serializer = VehicleModelSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)


class VehicleDetailAPIView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(
        operation_id="vehicles_retrieve",
        tags=["vehicles"],
        summary="Retrieve a vehicle",
        description=(
            "Return one active vehicle model with its active brand, variants, "
            "and variant images."
        ),
        responses={
            200: VehicleModelSerializer(),
            404: OpenApiResponse(description="Vehicle not found."),
        },
    )
    def get(self, request, vehicle_id):
        try:
            vehicle = get_vehicle_by_id(vehicle_id)
        except VehicleModel.DoesNotExist:
            raise NotFound from None

        serializer = VehicleModelSerializer(vehicle)
        return Response(serializer.data)
