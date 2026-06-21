from django.contrib import admin
from .models import Flight, Aircraft, Airport, UserProfile, UploadedFile

@admin.register(Aircraft)
class AircraftAdmin(admin.ModelAdmin):
    list_display = ['type_code', 'manufacturer', 'model']
    search_fields = ['type_code', 'manufacturer', 'model']

@admin.register(Airport)
class AirportAdmin(admin.ModelAdmin):
    list_display = ['icao_code', 'name', 'city', 'country']
    search_fields = ['icao_code', 'name']

@admin.register(Flight)
class FlightAdmin(admin.ModelAdmin):
    list_display = ['callsign', 'user', 'flight_date']
    list_filter = ['flight_date']
    search_fields = ['callsign', 'user__username']

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'total_hours']

@admin.register(UploadedFile)
class UploadedFileAdmin(admin.ModelAdmin):
    list_display = ['original_filename', 'user', 'created_at']