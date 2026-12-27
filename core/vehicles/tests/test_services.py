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
