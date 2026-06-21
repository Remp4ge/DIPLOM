from django.db import models

# Create your models here.
from django.db import models
from django.contrib.auth.models import User

class Role(models.TextChoices):
    PILOT = 'pilot', 'Пилот'
    MANAGER = 'manager', 'Менеджер'
    ADMIN = 'admin', 'Администратор'

class Aircraft(models.Model):
    """Модель для типов воздушных судов"""
    
    ENGINE_TYPES = [
        ('jet', 'Jet'),
        ('turboprop', 'Turboprop'),
        ('piston', 'Piston'),
    ]
    
    WAKE_CATEGORIES = [
        ('L', 'Light'),
        ('M', 'Medium'),
        ('H', 'Heavy'),
    ]
    
    type_code = models.CharField(max_length=10, unique=True, db_index=True)
    manufacturer = models.CharField(max_length=100)
    model = models.CharField(max_length=100)
    engine_type = models.CharField(max_length=20, choices=ENGINE_TYPES, default='jet')
    wake_category = models.CharField(max_length=1, choices=WAKE_CATEGORIES, default='M')
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'aircraft'
    
    def __str__(self):
        return f"{self.manufacturer} {self.model} ({self.type_code})"

class Airport(models.Model):
    
    icao_code = models.CharField(max_length=4, unique=True, db_index=True)
    iata_code = models.CharField(max_length=3, blank=True)
    name = models.CharField(max_length=200)
    city = models.CharField(max_length=100, blank=True)
    country = models.CharField(max_length=100, blank=True)
    lat = models.FloatField(default=0)
    lon = models.FloatField(default=0)
    elevation = models.IntegerField(default=0)
    timezone = models.CharField(max_length=50, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'airports'
    
    def __str__(self):
        return f"{self.icao_code} - {self.name}"

class Flight(models.Model):
    
    FLIGHT_RULES = [
        ('VFR', 'VFR'),
        ('IFR', 'IFR'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='flights')
    aircraft = models.ForeignKey(Aircraft, on_delete=models.PROTECT, null=True, blank=True)
    origin_airport = models.ForeignKey(Airport, on_delete=models.PROTECT, related_name='departures', null=True, blank=True)
    dest_airport = models.ForeignKey(Airport, on_delete=models.PROTECT, related_name='arrivals', null=True, blank=True)
    altn_airport = models.ForeignKey(Airport, on_delete=models.PROTECT, related_name='alternates', null=True, blank=True)

    callsign = models.CharField(max_length=20, db_index=True, blank=True)
    flight_rules = models.CharField(max_length=4, choices=FLIGHT_RULES, default='IFR')

    route = models.TextField(blank=True)
    route_distance = models.IntegerField(default=0)

    flight_date = models.DateField(db_index=True, null=True, blank=True)
    sched_off = models.DateTimeField(null=True, blank=True)
    sched_on = models.DateTimeField(null=True, blank=True)
    block_time = models.IntegerField(default=0)
    enroute_time = models.IntegerField(default=0)

    trip_fuel = models.IntegerField(default=0)
    contingency_fuel = models.IntegerField(default=0)
    alternate_fuel = models.IntegerField(default=0)
    final_reserve_fuel = models.IntegerField(default=0)
    taxi_fuel = models.IntegerField(default=0)
    ramp_fuel = models.IntegerField(default=0)

    pax_count = models.IntegerField(default=0)
    payload = models.IntegerField(default=0)
    oew = models.IntegerField(default=0)
    zfw = models.IntegerField(default=0)
    tow = models.IntegerField(default=0)
    law = models.IntegerField(default=0)

    takeoff_runway = models.CharField(max_length=10, blank=True)
    takeoff_wind = models.CharField(max_length=20, blank=True)
    takeoff_oat = models.IntegerField(null=True, blank=True)
    takeoff_qnh = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    takeoff_flap = models.IntegerField(null=True, blank=True)
    takeoff_v1 = models.IntegerField(null=True, blank=True)
    takeoff_vr = models.IntegerField(null=True, blank=True)
    takeoff_v2 = models.IntegerField(null=True, blank=True)

    landing_runway = models.CharField(max_length=10, blank=True)
    landing_wind = models.CharField(max_length=20, blank=True)
    landing_oat = models.IntegerField(null=True, blank=True)
    landing_qnh = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    landing_flap = models.IntegerField(null=True, blank=True)
    landing_vref = models.IntegerField(null=True, blank=True)

    atc_plan = models.TextField(blank=True)

    route_points = models.JSONField(default=list, blank=True)
    notams = models.JSONField(default=list, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    uploaded_file = models.FileField(upload_to='uploads/%Y/%m/%d/', null=True, blank=True)

    class Meta:
        db_table = 'flights'
        ordering = ['-flight_date', '-sched_off']
    
    def __str__(self):
        return f"{self.callsign}"
    
    reg = models.CharField(max_length=20, blank=True, null=True)

class UserProfile(models.Model):
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    license_number = models.CharField(max_length=50, blank=True)
    total_hours = models.FloatField(default=0)
    avatar = models.ImageField(upload_to='avatars/', null=True, blank=True)
    theme = models.CharField(max_length=20, default='light')
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.PILOT)
    group = models.ForeignKey('Group', on_delete=models.SET_NULL, null=True, blank=True, related_name='members')
    patronymic = models.CharField(max_length=100, blank=True, null=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'user_profiles'
    
    def __str__(self):
        return f"{self.user.username}'s profile"

class UploadedFile(models.Model):
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='uploaded_files')
    file = models.FileField(upload_to='uploads/%Y/%m/%d/')
    original_filename = models.CharField(max_length=255)
    file_size = models.IntegerField(default=0)
    
    flight_callsign = models.CharField(max_length=20, blank=True)
    is_processed = models.BooleanField(default=False)
    process_error = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'uploaded_files'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.original_filename}"
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='uploaded_files')
    file = models.FileField(upload_to='uploads/%Y/%m/%d/')
    original_filename = models.CharField(max_length=255)
    file_size = models.IntegerField(default=0)
    
    flight_callsign = models.CharField(max_length=20, blank=True)
    is_processed = models.BooleanField(default=False)
    process_error = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'uploaded_files'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.original_filename}"
    
class RealFlight(models.Model):
    
    callsign = models.CharField(max_length=20)
    airline = models.CharField(max_length=50)
    tail_number = models.CharField(max_length=20)
    
    origin = models.CharField(max_length=10)
    origin_name = models.CharField(max_length=100)
    origin_lat = models.FloatField()
    origin_lon = models.FloatField()
    
    destination = models.CharField(max_length=10)
    dest_name = models.CharField(max_length=100)
    dest_lat = models.FloatField()
    dest_lon = models.FloatField()
    
    aircraft_type = models.CharField(max_length=10)
    distance = models.IntegerField()
    flight_time = models.IntegerField()
    
    flight_date = models.DateField(null=True, blank=True)
    dep_time = models.TimeField(null=True, blank=True)
    arr_time = models.TimeField(null=True, blank=True)
    
    frequency_weekly = models.IntegerField(default=7)
    
    is_active = models.BooleanField(default=True)
    
    class Meta:
        db_table = 'real_flights'
        ordering = ['-flight_date', 'airline', 'callsign']
    
    def __str__(self):
        date_str = self.flight_date.strftime('%d.%m.%Y') if self.flight_date else '—'
        return f"{self.callsign} ({self.airline}): {self.origin} → {self.destination} [{date_str}]"
class TrackedAircraft(models.Model):
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='tracked_aircraft')
    icao24 = models.CharField(max_length=20)
    callsign = models.CharField(max_length=20, blank=True)
    is_active = models.BooleanField(default=True)
    added_at = models.DateTimeField(auto_now_add=True)
    last_seen = models.DateTimeField(null=True, blank=True)
    last_lat = models.FloatField(null=True, blank=True) 
    last_lon = models.FloatField(null=True, blank=True)
    
    class Meta:
        unique_together = ['user', 'icao24']
    
    def __str__(self):
        return f"{self.callsign or self.icao24} ({self.user.username})"

class Group(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='created_groups')

    def __str__(self):
        return self.name

    class Meta:
        db_table = 'groups'
        ordering = ['name']