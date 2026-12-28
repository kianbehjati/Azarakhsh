import uuid
from typing import TYPE_CHECKING

import pytest
from rest_framework import status
from rest_framework.reverse import reverse

from core.users.models import User
from core.users.models import UserRole
from core.vehicles.models import VehicleBrand
from core.vehicles.models import VehicleModel

if TYPE_CHECKING:
    from rest_framework.test import APIClient


RATE_LIMIT = 30


class TestVehicleModelsPermission:
    def test_create_brand_with_non_admin_manager_user(self, db, client: APIClient):
        url = reverse("api:brand-create")
        user = User.objects.create(mobile="+989998887766")
        client.force_login(user)
        resp = client.post(url, data={})
        assert resp.status_code == status.HTTP_403_FORBIDDEN

    def test_create_model_with_non_admin_manager_user(self, db, client: APIClient):
        url = reverse("api:models-create")
        user = User.objects.create(mobile="+989998887766")
        client.force_login(user)
        resp = client.post(url, data={})
        assert resp.status_code == status.HTTP_403_FORBIDDEN

    def test_alter_model_with_non_admin_manager_user(self, db, client: APIClient):
        url = reverse("api:vehicle-patch", kwargs={"vehicle_id": uuid.uuid4()})
        user = User.objects.create(mobile="+989998887766")
        client.force_login(user)
        resp = client.patch(url, data={})
        assert resp.status_code == status.HTTP_403_FORBIDDEN

    @pytest.mark.parametrize(
        "role",
        [UserRole.SYSTEM_ADMIN, UserRole.SALES_MANAGER],
    )
    def test_create_brand_with_admin_manager_user(
        self,
        db,
        client: APIClient,
        role,
    ):
        url = reverse("api:brand-create")
        user = User.objects.create(mobile="+989998887766", role=role)
        client.force_login(user)
        resp = client.post(
            url,
            data={"name": "Toyota", "slug": "toyota"},
        )
        assert resp.status_code == status.HTTP_201_CREATED
        assert VehicleBrand.objects.filter(slug="toyota").exists()

    @pytest.mark.parametrize(
        "role",
        [UserRole.SYSTEM_ADMIN, UserRole.SALES_MANAGER],
    )
    def test_create_model_with_admin_manager_user(
        self,
        db,
        client: APIClient,
        role,
    ):
        brand = VehicleBrand.objects.create(name="Toyota", slug="toyota")
        url = reverse("api:models-create")
        user = User.objects.create(mobile="+989998887766", role=role)
        client.force_login(user)
        resp = client.post(
            url,
            data={
                "brand": str(brand.id),
                "name": "Corolla",
                "slug": "corolla",
            },
        )
        assert resp.status_code == status.HTTP_201_CREATED
        assert VehicleModel.objects.filter(
            brand=brand,
            slug="corolla",
        ).exists()

    @pytest.mark.parametrize(
        "role",
        [UserRole.SYSTEM_ADMIN, UserRole.SALES_MANAGER],
    )
    def test_alter_model_with_admin_manager_user(
        self,
        db,
        client: APIClient,
        role,
    ):
        brand = VehicleBrand.objects.create(name="Toyota", slug="toyota")
        vehicle = VehicleModel.objects.create(
            brand=brand,
            name="Corolla",
            slug="corolla",
        )
        url = reverse("api:vehicle-patch", kwargs={"vehicle_id": vehicle.id})
        user = User.objects.create(mobile="+989998887766", role=role)
        client.force_login(user)
        resp = client.patch(
            url,
            data={
                "name": "Camry",
                "slug": "camry",
                "is_active": False,
            },
        )
        assert resp.status_code == status.HTTP_206_PARTIAL_CONTENT
        vehicle.refresh_from_db()
        assert vehicle.name == "Camry"
        assert vehicle.slug == "camry"
        assert vehicle.is_active is False
        assert resp.data["name"] == "Camry"
        assert resp.data["slug"] == "camry"
        assert resp.data["is_active"] is False

    def test_alter_model_is_limited_to_30_requests_per_minute_per_user(
        self,
        db,
        client: APIClient,
    ):
        brand = VehicleBrand.objects.create(name="Toyota", slug="toyota")
        vehicle = VehicleModel.objects.create(
            brand=brand,
            name="Corolla",
            slug="corolla",
        )
        url = reverse("api:vehicle-patch", kwargs={"vehicle_id": vehicle.id})
        admin_user = User.objects.create(
            mobile="+989998887766",
            role=UserRole.SYSTEM_ADMIN,
        )
        second_admin_user = User.objects.create(
            mobile="+989998887765",
            role=UserRole.SYSTEM_ADMIN,
        )
        client.force_login(admin_user)
        for index in range(RATE_LIMIT):
            resp = client.patch(url, data={"name": f"Model {index}"})
            assert resp.status_code == status.HTTP_206_PARTIAL_CONTENT

        resp = client.patch(url, data={"name": "Too Many"})
        assert resp.status_code == status.HTTP_429_TOO_MANY_REQUESTS
        vehicle.refresh_from_db()
        assert vehicle.name == f"Model {RATE_LIMIT - 1}"

        client.force_login(second_admin_user)
        resp = client.patch(url, data={"name": "Other Admin"})
        assert resp.status_code == status.HTTP_206_PARTIAL_CONTENT
        vehicle.refresh_from_db()
        assert vehicle.name == "Other Admin"
