from rest_framework.throttling import UserRateThrottle


class BrandCreateThrottle(UserRateThrottle):
    scope = "brand_create"
    rate = "30/min"
