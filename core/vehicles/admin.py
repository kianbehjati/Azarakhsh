from django.contrib import admin

from core.vehicles.models import VehicleBrand
from core.vehicles.models import VehicleImage
from core.vehicles.models import VehicleModel
from core.vehicles.models import VehicleVariant

admin.site.register(VehicleVariant)
admin.site.register(VehicleImage)
admin.site.register(VehicleModel)
admin.site.register(VehicleBrand)
