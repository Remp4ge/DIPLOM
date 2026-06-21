from rest_framework import serializers
from .models import Flight, Airport, Aircraft

class AirportSerializer(serializers.ModelSerializer):
    class Meta:
        model = Airport
        fields = ['id', 'icao_code', 'name', 'lat', 'lon']

class AircraftSerializer(serializers.ModelSerializer):
    class Meta:
        model = Aircraft
        fields = ['id', 'type_code', 'manufacturer', 'model']

class FlightSerializer(serializers.ModelSerializer):
    origin_airport = AirportSerializer(read_only=True)
    dest_airport = AirportSerializer(read_only=True)
    aircraft = AircraftSerializer(read_only=True)
    
    class Meta:
        model = Flight
        fields = ['id', 'callsign', 'origin_airport', 'dest_airport', 'aircraft', 'route_points', 'flight_date']