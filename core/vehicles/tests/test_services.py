from typing import TYPE_CHECKING

from rest_framework import status
from rest_framework.reverse import reverse

from core.users.models import User

if TYPE_CHECKING:
    from rest_framework.test import APIClient


class TestVehicleModelsPermission:
    def test_create_brand(self, db, client: APIClient):
        url = reverse("api:brand-create")
        user = User.objects.create(mobile="+989998887766")
        client.force_login(user)
        resp = client.post(url, data={})
        assert resp.status_code == status.HTTP_403_FORBIDDEN
