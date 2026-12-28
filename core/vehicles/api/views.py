from typing import TYPE_CHECKING

from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter
from drf_spectacular.utils import OpenApiResponse
from drf_spectacular.utils import extend_schema
from drf_spectacular.utils import inline_serializer
from rest_framework import serializers
from rest_framework import status
from rest_framework.exceptions import NotFound
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from core.vehicles.models import VehicleModel
from core.vehicles.permissions import OnlyAdminAndSalesManager
from core.vehicles.selectors import get_all_vehicles
from core.vehicles.selectors import get_vehicle_by_id
from core.vehicles.serializers.vehicle_serializer import VehicleModelSerializer
from core.vehicles.services import create_vehicle_brand
from core.vehicles.services import create_vehicle_model
from core.vehicles.services import update_vehicle_model
from core.vehicles.throttles import VehiclePostThrottle

if TYPE_CHECKING:
    from rest_framework.request import Request


class VehiclePagination(PageNumberPagination):
    page_size = 20


class VehicleListAPI(APIView):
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


class VehicleDetailAPI(APIView):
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


class BrandCreateAPI(APIView):
    permission_classes = [OnlyAdminAndSalesManager]
    throttle_classes = [VehiclePostThrottle]

    @extend_schema(
        operation_id="brands_create",
        tags=["vehicles"],
        summary="Create a brand",
        description="Create a new vehicle brand.",
        request=inline_serializer(
            name="VehicleBrandCreateRequest",
            fields={
                "name": serializers.CharField(max_length=255),
                "slug": serializers.SlugField(max_length=255),
                "logo_key": serializers.CharField(
                    max_length=512,
                    required=False,
                    allow_blank=True,
                ),
                "is_active": serializers.BooleanField(
                    required=False,
                    default=True,
                ),
            },
        ),
        responses={
            201: inline_serializer(
                name="VehicleBrandCreateResponse",
                fields={
                    "name": serializers.CharField(max_length=255),
                    "slug": serializers.SlugField(max_length=255),
                    "logo_key": serializers.CharField(max_length=512),
                    "is_active": serializers.BooleanField(),
                },
            ),
            400: OpenApiResponse(description="Invalid brand data."),
        },
    )
    def post(self, request: Request):
        data = create_vehicle_brand(request.data)
        return Response(data, status=status.HTTP_201_CREATED)


class ModelsCreateAPI(APIView):
    permission_classes = [OnlyAdminAndSalesManager]

    @extend_schema(
        operation_id="models_create",
        tags=["vehicles"],
        summary="Create a model",
        description="Create a new vehicle model.",
        request=inline_serializer(
            name="VehicleModelCreateRequest",
            fields={
                "brand": serializers.UUIDField(),
                "name": serializers.CharField(max_length=255),
                "slug": serializers.SlugField(max_length=255),
                "is_active": serializers.BooleanField(
                    required=False,
                    default=True,
                ),
            },
        ),
        responses={
            201: inline_serializer(
                name="VehicleModelCreateResponse",
                fields={
                    "brand": serializers.UUIDField(),
                    "name": serializers.CharField(max_length=255),
                    "slug": serializers.SlugField(max_length=255),
                    "is_active": serializers.BooleanField(),
                },
            ),
            400: OpenApiResponse(description="Invalid model data."),
        },
    )
    def post(self, request: Request):
        data = create_vehicle_model(request.data)
        return Response(data, status=status.HTTP_201_CREATED)


class VehiclePatchAPI(APIView):
    permission_classes = [OnlyAdminAndSalesManager]
    throttle_classes = [VehiclePostThrottle]

    @extend_schema(
        operation_id="vehicles_partial_update",
        tags=["vehicles"],
        summary="Update a vehicle",
        description="Partially update an existing vehicle model.",
        request=inline_serializer(
            name="VehicleModelPatchRequest",
            fields={
                "brand": serializers.UUIDField(required=False),
                "name": serializers.CharField(
                    max_length=255,
                    required=False,
                ),
                "slug": serializers.SlugField(
                    max_length=255,
                    required=False,
                ),
                "is_active": serializers.BooleanField(required=False),
            },
        ),
        responses={
            206: inline_serializer(
                name="VehicleModelPatchResponse",
                fields={
                    "brand": serializers.UUIDField(),
                    "name": serializers.CharField(max_length=255),
                    "slug": serializers.SlugField(max_length=255),
                    "is_active": serializers.BooleanField(),
                },
            ),
            400: OpenApiResponse(description="Invalid model data."),
            404: OpenApiResponse(description="Vehicle model not found."),
        },
    )
    def patch(self, request: Request, vehicle_id):
        data = update_vehicle_model(vehicle_id, request.data)
        return Response(data, status=status.HTTP_206_PARTIAL_CONTENT)
