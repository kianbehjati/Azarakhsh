from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import AllowAny
from rest_framework.views import APIView

from core.vehicles.selectors import get_all_vehicles
from core.vehicles.serializers.vehicle_serializer import VehicleModelSerializer


class VehiclePagination(PageNumberPagination):
    page_size = 20


class VehicleListAPIView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        paginator = VehiclePagination()
        page = paginator.paginate_queryset(get_all_vehicles(), request, view=self)
        serializer = VehicleModelSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)
