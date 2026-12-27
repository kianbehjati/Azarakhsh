import uuid
from typing import TYPE_CHECKING

import pytest
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from rest_framework import status
from rest_framework.reverse import reverse

from core.users.models import User
from core.users.models import UserRole
from core.vehicles.models import VehicleBrand

if TYPE_CHECKING:
    from rest_framework.test import APIClient


@pytest.fixture
def brand_create_url():
    return reverse("api:brand-create")


@pytest.fixture
def admin_user(db):
    return User.objects.create(
        mobile="+989998887766",
        role=UserRole.SYSTEM_ADMIN,
    )


@pytest.fixture
def second_admin_user(db):
    return User.objects.create(
        mobile="+989998887765",
        role=UserRole.SYSTEM_ADMIN,
    )


@pytest.fixture
def clear_cache():
    cache.clear()
    yield
    cache.clear()


RATE_LIMIT = 30


def test_brand_slug_is_unique(db):
    VehicleBrand.objects.create(name="Toyota", slug="toyota")

    with pytest.raises(IntegrityError):
        VehicleBrand.objects.create(name="Toyota Motors", slug="toyota")


def test_brand_name_and_slug_are_required(db):
    with pytest.raises(ValidationError) as exc_info:
        VehicleBrand(name="", slug="toyota").full_clean()
    assert "name" in exc_info.value.message_dict

    with pytest.raises(ValidationError) as exc_info:
        VehicleBrand(name="Toyota", slug="").full_clean()
    assert "slug" in exc_info.value.message_dict


def test_brand_is_active_defaults_to_true(db):
    brand = VehicleBrand.objects.create(name="Toyota", slug="toyota")

    assert brand.is_active is True


def test_brand_id_is_generated_by_server(db):
    brand = VehicleBrand.objects.create(name="Toyota", slug="toyota")

    assert isinstance(brand.id, uuid.UUID)


def test_create_brand_requires_name_and_slug(
    brand_create_url,
    client: APIClient,
    admin_user,
):
    client.force_login(admin_user)

    resp = client.post(brand_create_url, data={})

    assert resp.status_code == status.HTTP_400_BAD_REQUEST
    assert {"name", "slug"} <= set(resp.data)
    assert VehicleBrand.objects.count() == 0


def test_create_brand_slug_is_unique_across_all_brands(
    brand_create_url,
    client: APIClient,
    admin_user,
):
    VehicleBrand.objects.create(name="Toyota", slug="toyota")
    client.force_login(admin_user)

    resp = client.post(
        brand_create_url,
        data={"name": "Another Toyota", "slug": "toyota"},
    )

    assert resp.status_code == status.HTTP_400_BAD_REQUEST
    assert "slug" in resp.data
    assert VehicleBrand.objects.count() == 1


def test_create_brand_without_logo_key(
    brand_create_url,
    client: APIClient,
    admin_user,
):
    client.force_login(admin_user)

    resp = client.post(
        brand_create_url,
        data={"name": "Toyota", "slug": "toyota"},
    )

    assert resp.status_code == status.HTTP_201_CREATED
    brand = VehicleBrand.objects.get(slug="toyota")
    assert brand.logo_key == ""


def test_create_brand_stores_logo_key_string(
    brand_create_url,
    client: APIClient,
    admin_user,
):
    client.force_login(admin_user)
    logo_key = "brands/toyota/logo.png"

    resp = client.post(
        brand_create_url,
        data={
            "name": "Toyota",
            "slug": "toyota",
            "logo_key": logo_key,
        },
    )

    assert resp.status_code == status.HTTP_201_CREATED
    brand = VehicleBrand.objects.get(slug="toyota")
    assert brand.logo_key == logo_key


def test_create_brand_is_active_defaults_to_true(
    brand_create_url,
    client: APIClient,
    admin_user,
):
    client.force_login(admin_user)

    resp = client.post(
        brand_create_url,
        data={"name": "Toyota", "slug": "toyota"},
    )

    assert resp.status_code == status.HTTP_201_CREATED
    brand = VehicleBrand.objects.get(slug="toyota")
    assert brand.is_active is True


def test_create_brand_persists_one_brand_and_returns_201(
    brand_create_url,
    client: APIClient,
    admin_user,
):
    client.force_login(admin_user)

    resp = client.post(
        brand_create_url,
        data={"name": "Toyota", "slug": "toyota"},
    )

    assert resp.status_code == status.HTTP_201_CREATED
    assert VehicleBrand.objects.count() == 1
    brand = VehicleBrand.objects.get()
    assert brand.name == "Toyota"
    assert brand.slug == "toyota"
    assert resp.data == {
        "name": "Toyota",
        "slug": "toyota",
        "logo_key": "",
        "is_active": True,
    }


def test_create_brand_generates_id_server_side(
    brand_create_url,
    client: APIClient,
    admin_user,
):
    client.force_login(admin_user)
    client_supplied_id = uuid.uuid4()

    resp = client.post(
        brand_create_url,
        data={
            "id": str(client_supplied_id),
            "name": "Toyota",
            "slug": "toyota",
        },
    )

    assert resp.status_code == status.HTTP_201_CREATED
    brand = VehicleBrand.objects.get(slug="toyota")
    assert isinstance(brand.id, uuid.UUID)
    assert brand.id != client_supplied_id


def test_create_brand_is_limited_to_30_requests_per_minute_per_user(
    clear_cache,
    brand_create_url,
    client: APIClient,
    admin_user,
    second_admin_user,
):

    client.force_login(admin_user)
    for index in range(30):
        resp = client.post(
            brand_create_url,
            data={
                "name": f"Brand {index}",
                "slug": f"brand-{index}",
            },
        )
        assert resp.status_code == status.HTTP_201_CREATED

    resp = client.post(
        brand_create_url,
        data={"name": "Brand 30", "slug": "brand-30"},
    )
    assert resp.status_code == status.HTTP_429_TOO_MANY_REQUESTS
    assert VehicleBrand.objects.count() == RATE_LIMIT

    client.force_login(second_admin_user)
    resp = client.post(
        brand_create_url,
        data={"name": "Other Brand", "slug": "other-brand"},
    )
    assert resp.status_code == status.HTTP_201_CREATED
