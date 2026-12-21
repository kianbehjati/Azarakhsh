import pytest
from django.contrib.auth import get_user_model
from django.db.utils import IntegrityError

from core.users.exceptions import NonValidNationalId
from core.users.exceptions import NonValidPhoneNumber
from core.users.models import Customer

USER = get_user_model()


def test_user_unique_mobile_number(db):
    USER.objects.create(mobile="+989998887766")
    with pytest.raises(IntegrityError):
        USER.objects.create(mobile="+989998887766")


def test_customer_unique_national_id(db):
    user = USER.objects.create(mobile="+989998887766")
    user2 = USER.objects.create(mobile="+989998887765")
    Customer.objects.create(user=user, national_id="0012345679")
    with pytest.raises(IntegrityError):
        Customer.objects.create(user=user2, national_id="0012345679")


def test_user_mobile_number_format(db):
    with pytest.raises(NonValidPhoneNumber):
        USER.objects.create(mobile="+98999")


def test_customer_national_id_format(db):
    user = USER.objects.create(mobile="+989998887766")
    with pytest.raises(NonValidNationalId):
        Customer.objects.create(user=user, national_id="000000000")
