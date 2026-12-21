from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _


class NonValidPhoneNumber(ValidationError):  # noqa: N818
    default_message = _("Invalid Iranian mobile number.")

    def __init__(self, message=None):
        super().__init__(message or self.default_message)


class NonValidNationalId(ValidationError):  # noqa: N818
    default_message = _("Invalid Iranian national ID.")

    def __init__(self, message=None):
        super().__init__(message or self.default_message)
