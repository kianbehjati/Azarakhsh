from rest_framework.throttling import UserRateThrottle


class VehiclePostThrottle(UserRateThrottle):
    scope = "brand_create"
    rate = "30/min"
