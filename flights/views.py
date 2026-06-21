import json
from django.shortcuts import redirect, render, get_object_or_404
from django.contrib.auth import authenticate, login
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import User
from .models import UserProfile, Role
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib import messages
from django.db.models import Count, Sum, Q
from django.http import JsonResponse, HttpResponse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from datetime import datetime, timedelta
from .models import Flight, Aircraft, Airport, UserProfile, RealFlight, Group
from .forms import UserRegistrationForm
from rest_framework import generics, permissions
from .serializers import FlightSerializer

def is_admin(user):
    return hasattr(user, 'profile') and user.profile.role == 'admin'

def is_manager(user):
    return hasattr(user, 'profile') and user.profile.role == 'manager'

def is_pilot(user):
    return hasattr(user, 'profile') and user.profile.role == 'pilot'

@login_required
@user_passes_test(is_manager)
@csrf_exempt
def manager_add_flight_api(request):
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Method not allowed'}, status=405)
    
    data = json.loads(request.body)
    flight_id = data.get('flight_id')
    flight_date = data.get('flight_date')
    pilot_id = data.get('pilot_id')
    
    try:
        template = RealFlight.objects.get(id=flight_id)
        pilot = User.objects.get(id=pilot_id)
        
        origin_airport, _ = Airport.objects.get_or_create(
            icao_code=template.origin,
            defaults={'name': template.origin_name, 'lat': template.origin_lat, 'lon': template.origin_lon}
        )
        dest_airport, _ = Airport.objects.get_or_create(
            icao_code=template.destination,
            defaults={'name': template.dest_name, 'lat': template.dest_lat, 'lon': template.dest_lon}
        )
        
        aircraft, _ = Aircraft.objects.get_or_create(
            type_code=template.aircraft_type,
            defaults={'manufacturer': template.aircraft_type, 'model': template.aircraft_type}
        )
        
        flight_date_obj = datetime.strptime(flight_date, '%Y-%m-%d').date()
        
        flight = Flight.objects.create(
            user=pilot,
            aircraft=aircraft,
            origin_airport=origin_airport,
            dest_airport=dest_airport,
            callsign=template.callsign,
            route=f"{template.origin} → {template.destination}",
            route_distance=template.distance,
            flight_date=flight_date_obj,
            sched_off=datetime.combine(flight_date_obj, template.dep_time) if template.dep_time else timezone.now(),
            sched_on=datetime.combine(flight_date_obj, template.arr_time) if template.arr_time else timezone.now() + timedelta(minutes=template.flight_time),
            enroute_time=template.flight_time,
            trip_fuel=template.distance * 6,
            reg=template.tail_number,
        )
        
        return JsonResponse({
            'success': True,
            'flight_id': flight.id,
            'message': f'Рейс {template.callsign} добавлен пилоту {pilot.username}'
        })
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=400)

def role_select(request):
    return render(request, 'flights/role_select.html')

def login_with_role(request, role):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            if hasattr(user, 'profile') and user.profile.role == role:
                login(request, user)
                
                if role == 'admin':
                    return redirect('flights:admin_panel')
                elif role == 'manager':
                    return redirect('flights:manager_panel')
                else:
                    return redirect('dashboard')
            else:
                messages.error(request, f'Ошибка: у вас нет роли "{role}"')
        else:
            messages.error(request, 'Неверный логин или пароль')
    
    return render(request, 'registration/login.html', {'role': role})

@login_required
@user_passes_test(is_admin)
def admin_panel(request):
    users = User.objects.filter(is_superuser=False).select_related('profile')
    return render(request, 'flights/admin_panel.html', {'users': users})
@login_required
@user_passes_test(is_admin)
@csrf_exempt
def create_user(request):
    if request.method == 'POST':
        data = json.loads(request.body)
        username = data.get('username')
        password = data.get('password')
        first_name = data.get('first_name', '')
        last_name = data.get('last_name', '')
        patronymic = data.get('patronymic', '')
        role = data.get('role', 'pilot')
        group_id = data.get('group_id')
        
        if User.objects.filter(username=username).exists():
            return JsonResponse({'success': False, 'error': 'Логин уже существует'})
        
        user = User.objects.create_user(
            username=username,
            password=password,
            first_name=first_name,
            last_name=last_name
        )
        profile, _ = UserProfile.objects.get_or_create(user=user)
        profile.role = role
        profile.patronymic = patronymic
        if group_id:
            profile.group_id = group_id
        profile.save()
        
        return JsonResponse({'success': True, 'message': f'Пользователь {username} создан'})
    
    return JsonResponse({'success': False, 'error': 'Метод не разрешён'})
@login_required
@user_passes_test(is_admin)
@csrf_exempt
def delete_user(request, user_id):
    if request.method == 'DELETE':
        user = get_object_or_404(User, id=user_id, is_superuser=False)
        user.delete()
        return JsonResponse({'success': True})
    return JsonResponse({'success': False})
@login_required
@user_passes_test(is_manager)
def manager_panel(request):
    manager_group = request.user.profile.group
    
    pilots = User.objects.filter(
        profile__role='pilot',
        profile__group=manager_group
    ).select_related('profile')
    
    return render(request, 'flights/manager_panel.html', {'pilots': pilots})
@login_required
@user_passes_test(is_manager)
def manager_add_flight(request, pilot_id):
    pilot = get_object_or_404(User, id=pilot_id, profile__role='pilot')
    return render(request, 'flights/manager_add_flight.html', {'pilot': pilot})

class FlightListAPI(generics.ListAPIView):
    serializer_class = FlightSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        return Flight.objects.filter(user=self.request.user)
@csrf_exempt
def set_language(request):
    if request.method == 'POST':
        lang = request.POST.get('lang', 'ru')
        if lang in ['ru', 'en']:
            request.session['lang'] = lang
            return JsonResponse({'success': True})
    return JsonResponse({'success': False}, status=400)


@login_required
def dashboard(request):
    if hasattr(request.user, 'profile') and request.user.profile.role != 'pilot':
        if request.user.profile.role == 'admin':
            return redirect('flights:admin_panel')
        elif request.user.profile.role == 'manager':
            return redirect('flights:manager_panel')
    
    
    recent_flights = Flight.objects.filter(user=request.user).select_related(
        'aircraft', 'origin_airport', 'dest_airport'
    )[:10]
    
    aircraft_stats_qs = Flight.objects.filter(
        user=request.user
    ).values('aircraft__type_code').annotate(
        count=Count('id'),
        hours=Sum('enroute_time') / 60.0
    ).order_by('-count')

    print("=== СТАТИСТИКА ПО ВСЕМ ПОЛЕТАМ ===")
    print(f"Всего полетов: {Flight.objects.filter(user=request.user).count()}")
    
    aircraft_types = []
    aircraft_counts = []
    aircraft_hours = []
    
    for stat in aircraft_stats_qs:
        aircraft_types.append(stat['aircraft__type_code'] or 'Unknown')
        aircraft_counts.append(stat['count'])
        aircraft_hours.append(float(stat['hours']) if stat['hours'] else 0)

    print(f"Типы ВС: {aircraft_types}")
    print(f"Количество: {aircraft_counts}")
    print(f"Часы: {aircraft_hours}")
    
    colors = ['#36A2EB', '#FF6384', '#FFCE56', '#4BC0C0', '#9966FF', '#FF9F40', '#FF8C42', '#6A4C93']

    context = {
        'recent_flights': recent_flights,
        'aircraft_types': json.dumps(aircraft_types),
        'aircraft_counts': json.dumps(aircraft_counts),
        'aircraft_hours': json.dumps(aircraft_hours),
        'aircraft_colors': json.dumps(colors[:len(aircraft_types)]),
    }
    
    return render(request, 'flights/dashboard.html', context)
    
    calendar_data = {}
    flights_this_year = Flight.objects.filter(
        user=request.user,
        flight_date__year=timezone.now().year
    ).values('flight_date').annotate(
        count=Count('id')
    )
    
    for flight in flights_this_year:
        if flight['flight_date']:
            date_str = flight['flight_date'].strftime('%Y-%m-%d')
            calendar_data[date_str] = flight['count']
    
    context = {
        'recent_flights': recent_flights,
        'aircraft_types': json.dumps(aircraft_types),
        'aircraft_counts': json.dumps(aircraft_counts),
        'aircraft_hours': json.dumps(aircraft_hours),
        'aircraft_colors': json.dumps(colors[:len(aircraft_types)]),
        'calendar_data': json.dumps(calendar_data),
    }
    
    return render(request, 'flights/dashboard.html', context)

@login_required
def flight_detail(request, flight_id):
    flight = get_object_or_404(Flight, id=flight_id, user=request.user)
    return render(request, 'flights/flight_detail.html', {'flight': flight})

@login_required
def flight_list(request):
    flights = Flight.objects.filter(user=request.user).select_related(
        'aircraft', 'origin_airport', 'dest_airport'
    ).order_by('-flight_date')
    return render(request, 'flights/list.html', {'flights': flights})

@login_required
def delete_flight(request, flight_id):
    flight = get_object_or_404(Flight, id=flight_id, user=request.user)
    flight.delete()
    messages.success(request, f'Flight {flight.callsign} deleted')
    return redirect('dashboard')

@login_required
def get_calendar_data(request):
    year = int(request.GET.get('year', timezone.now().year))
    month = int(request.GET.get('month', timezone.now().month))
    
    flights = Flight.objects.filter(
        user=request.user,
        flight_date__year=year,
        flight_date__month=month
    ).values('flight_date').annotate(count=Count('id'))
    
    data = {}
    for flight in flights:
        if flight['flight_date']:
            day = str(flight['flight_date'].day)
            data[day] = flight['count']
    
    return JsonResponse(data)

@login_required
def clear_all_data(request):
    if request.method == 'POST':
        Flight.objects.filter(user=request.user).delete()
        return JsonResponse({'success': True})
    return JsonResponse({'success': False}, status=405)

def register(request):
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            UserProfile.objects.create(user=user)
            messages.success(request, 'Registration successful! Please log in.')
            return redirect('login')
    else:
        form = UserRegistrationForm()
    
    return render(request, 'registration/register.html', {'form': form})

@login_required
def get_real_flights(request):

    
    flights = RealFlight.objects.filter(is_active=True)

    airline = request.GET.get('airline')
    if airline:
        flights = flights.filter(airline=airline)
    
    aircraft = request.GET.get('aircraft')
    if aircraft:
        flights = flights.filter(aircraft_type=aircraft)
    
    origin = request.GET.get('origin')
    if origin:
        flights = flights.filter(origin=origin)
    
    destination = request.GET.get('destination')
    if destination:
        flights = flights.filter(destination=destination)
    
    date_from = request.GET.get('date_from')
    if date_from:
        flights = flights.filter(flight_date__gte=date_from)
    
    date_to = request.GET.get('date_to')
    if date_to:
        flights = flights.filter(flight_date__lte=date_to)

    airlines = RealFlight.objects.values_list('airline', flat=True).distinct()
    aircraft_types = RealFlight.objects.values_list('aircraft_type', flat=True).distinct()
    origins = RealFlight.objects.values_list('origin', flat=True).distinct()
    destinations = RealFlight.objects.values_list('destination', flat=True).distinct()  # ← НОВОЕ
    available_dates = RealFlight.objects.values_list('flight_date', flat=True).distinct().order_by('-flight_date')
    
    flights_data = []
    for f in flights:
        flights_data.append({
            'id': f.id,
            'callsign': f.callsign,
            'airline': f.airline,
            'tail_number': f.tail_number,
            'origin': f.origin,
            'origin_name': f.origin_name,
            'destination': f.destination,
            'dest_name': f.dest_name,
            'aircraft_type': f.aircraft_type,
            'distance': f.distance,
            'flight_time': f.flight_time,
            'flight_date': f.flight_date.strftime('%Y-%m-%d') if f.flight_date else None,
            'dep_time': f.dep_time.strftime('%H:%M') if f.dep_time else None,
            'arr_time': f.arr_time.strftime('%H:%M') if f.arr_time else None,
        })
    
    return JsonResponse({
        'success': True,
        'flights': flights_data,
        'filters': {
            'airlines': list(airlines),
            'aircraft_types': list(aircraft_types),
            'origins': list(origins),
            'destinations': list(destinations),
            'dates': [d.strftime('%Y-%m-%d') for d in available_dates if d],
        }
    })
@login_required
@csrf_exempt
def add_real_flight_to_user(request):

    
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Method not allowed'}, status=405)
    
    data = json.loads(request.body)
    flight_id = data.get('flight_id')
    flight_date = data.get('flight_date')
    
    try:
        template = RealFlight.objects.get(id=flight_id)
        
        origin_airport, _ = Airport.objects.get_or_create(
            icao_code=template.origin,
            defaults={'name': template.origin_name, 'lat': template.origin_lat, 'lon': template.origin_lon}
        )
        dest_airport, _ = Airport.objects.get_or_create(
            icao_code=template.destination,
            defaults={'name': template.dest_name, 'lat': template.dest_lat, 'lon': template.dest_lon}
        )
        
        aircraft, _ = Aircraft.objects.get_or_create(
            type_code=template.aircraft_type,
            defaults={'manufacturer': template.aircraft_type, 'model': template.aircraft_type}
        )
        
        flight_date_obj = datetime.strptime(flight_date, '%Y-%m-%d').date() if flight_date else timezone.now().date()
        
        flight = Flight.objects.create(
            user=request.user,
            aircraft=aircraft,
            origin_airport=origin_airport,
            dest_airport=dest_airport,
            callsign=template.callsign,
            route=f"{template.origin} → {template.destination}",
            route_distance=template.distance,
            flight_date=flight_date_obj,
            sched_off=datetime.combine(flight_date_obj, template.dep_time) if template.dep_time else timezone.now(),
            sched_on=datetime.combine(flight_date_obj, template.arr_time) if template.arr_time else timezone.now() + timedelta(minutes=template.flight_time),
            enroute_time=template.flight_time,
            trip_fuel=template.distance * 6,
            reg=template.tail_number,
        )
        
        return JsonResponse({
            'success': True,
            'flight_id': flight.id,
            'message': f'Рейс {template.callsign} ({template.tail_number}) добавлен!'
        })
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=400)
@login_required
def profile(request):
    
    user = request.user

    total_flights = Flight.objects.filter(user=user).count()
    total_hours = Flight.objects.filter(user=user).aggregate(total=Sum('enroute_time'))['total'] or 0
    total_distance = Flight.objects.filter(user=user).aggregate(total=Sum('route_distance'))['total'] or 0

    recent_flights = Flight.objects.filter(user=user).order_by('-flight_date')[:10]
    
    context = {
        'user': user,
        'total_flights': total_flights,
        'total_hours': round(total_hours / 60, 1),
        'total_distance': total_distance,
        'recent_flights': recent_flights,
    }
    return render(request, 'flights/profile.html', context)
@login_required
def stats_summary(request):

    
    total_flights = Flight.objects.filter(user=request.user).count()
    total_hours = Flight.objects.filter(user=request.user).aggregate(total=Sum('enroute_time'))['total'] or 0
    total_hours = round(total_hours / 60, 1)
    
    return JsonResponse({
        'success': True,
        'total_flights': total_flights,
        'total_hours': total_hours,
    })
@login_required
def get_flights_by_month(request):

    
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    
    if not start_date or not end_date:
        return JsonResponse({'success': False, 'error': 'Даты не указаны'}, status=400)
    
    flights = Flight.objects.filter(
        user=request.user,
        flight_date__gte=start_date,
        flight_date__lte=end_date
    ).select_related('origin_airport', 'dest_airport', 'aircraft')
    
    flights_data = []
    for flight in flights:
        flights_data.append({
            'id': flight.id,
            'callsign': flight.callsign,
            'origin_airport': {
                'icao_code': flight.origin_airport.icao_code if flight.origin_airport else None,
                'name': flight.origin_airport.name if flight.origin_airport else None,
                'lat': flight.origin_airport.lat if flight.origin_airport else None,
                'lon': flight.origin_airport.lon if flight.origin_airport else None,
            },
            'dest_airport': {
                'icao_code': flight.dest_airport.icao_code if flight.dest_airport else None,
                'name': flight.dest_airport.name if flight.dest_airport else None,
                'lat': flight.dest_airport.lat if flight.dest_airport else None,
                'lon': flight.dest_airport.lon if flight.dest_airport else None,
            },
            'aircraft': {
                'type_code': flight.aircraft.type_code if flight.aircraft else None,
            },
            'flight_date': flight.flight_date.strftime('%Y-%m-%d') if flight.flight_date else None,
        })
    
    return JsonResponse({
        'success': True,
        'flights': flights_data,
        'count': len(flights_data),
        'period': {'start': start_date, 'end': end_date}
    })
import requests
from .models import TrackedAircraft

@login_required
def search_live_aircraft(request):

    
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Method not allowed'}, status=405)
    
    data = json.loads(request.body)
    callsign = data.get('callsign', '').strip().upper()
    
    if not callsign:
        return JsonResponse({'success': False, 'error': 'Введите позывной'})
    
    try:
        url = "https://opensky-network.org/api/states/all"
        response = requests.get(url, timeout=10)
        
        if response.status_code == 200:
            states = response.json().get('states', [])
            
            print(f"🔍 Ищем самолет: {callsign}")
            
            for state in states:
                state_callsign = state[1].strip() if state[1] else ''
                if state_callsign and callsign in state_callsign.replace(' ', ''):

                    lon = state[5]
                    lat = state[6]
                    
                    print(f"✈️ Найден: {state_callsign}")
                    print(f"📊 RAW данные: lat={lat}, lon={lon}")

                    if lat is None or lon is None or lat == 0 or lon == 0:
                        return JsonResponse({'success': False, 'error': 'Самолет найден, но нет координат GPS'})

                    if not (-90 <= lat <= 90) or not (-180 <= lon <= 180):
                        return JsonResponse({'success': False, 'error': f'Невалидные координаты: {lat}, {lon}'})
                    
                    aircraft_data = {
                        'icao24': state[0],
                        'callsign': state_callsign,
                        'latitude': float(lat),
                        'longitude': float(lon),
                        'altitude': state[7],
                        'speed': state[9],
                        'heading': state[10],
                        'found': True
                    }
                    
                    print(f"✅ Координаты для карты: lat={lat}, lon={lon}")
                    
                    tracked, created = TrackedAircraft.objects.get_or_create(
                        user=request.user,
                        icao24=aircraft_data['icao24'],
                        defaults={
                            'callsign': aircraft_data['callsign'],
                            'is_active': True,
                            'last_seen': timezone.now(),
                            'last_lat': float(lat),
                            'last_lon': float(lon)
                        }
                    )
                    if not created:
                        tracked.is_active = True
                        tracked.last_seen = timezone.now()
                        tracked.last_lat = float(lat)
                        tracked.last_lon = float(lon)
                        tracked.save()
                    
                    return JsonResponse({'success': True, 'aircraft': aircraft_data})
            
            return JsonResponse({'success': False, 'error': 'Самолет не найден в воздухе'})
        else:
            return JsonResponse({'success': False, 'error': 'Ошибка API OpenSky'})
            
    except Exception as e:
        print(f"❌ Ошибка: {e}")
        return JsonResponse({'success': False, 'error': str(e)})
@login_required
def get_tracked_aircraft(request):
    """Получить список отслеживаемых бортов"""
    
    tracked = TrackedAircraft.objects.filter(user=request.user, is_active=True)
    
    url = "https://opensky-network.org/api/states/all"
    
    try:
        response = requests.get(url, timeout=10)
        states = response.json().get('states', []) if response.status_code == 200 else []
        
        aircraft_positions = {}
        for state in states:
            lon = state[5]  # долгота
            lat = state[6]  # широта
            if lat and lon and lat != 0 and lon != 0:
                if -90 <= lat <= 90 and -180 <= lon <= 180:
                    aircraft_positions[state[0]] = {
                        'lat': float(lat),
                        'lon': float(lon),
                        'alt': state[7],
                        'speed': state[9],
                        'heading': state[10],
                        'callsign': state[1].strip() if state[1] else ''
                    }
    except Exception as e:
        print(f"OpenSky error: {e}")
        aircraft_positions = {}
    
    result = []
    for t in tracked:
        pos = aircraft_positions.get(t.icao24, {})
        
        if pos:
            lat = pos.get('lat')
            lon = pos.get('lon')
            is_online = True
        else:
            lat = t.last_lat
            lon = t.last_lon
            is_online = False
        
        print(f"📌 {t.callsign}: lat={lat}, lon={lon}, online={is_online}")
        
        result.append({
            'id': t.id,
            'icao24': t.icao24,
            'callsign': t.callsign or pos.get('callsign', 'Unknown'),
            'latitude': lat,
            'longitude': lon,
            'altitude': pos.get('alt'),
            'speed': pos.get('speed'),
            'heading': pos.get('heading'),
            'is_online': is_online,
            'last_seen': t.last_seen.isoformat() if t.last_seen else None
        })
    
    return JsonResponse({'success': True, 'aircraft': result})
@login_required
def stop_tracking(request, aircraft_id):
    
    tracked = get_object_or_404(TrackedAircraft, id=aircraft_id, user=request.user)
    tracked.delete()
    
    return JsonResponse({'success': True, 'message': f'Отслеживание {tracked.callsign} остановлено'})


@login_required
def update_tracked_positions(request):
    
    return get_tracked_aircraft(request)

from .models import Group

@login_required
@user_passes_test(is_admin)
def admin_panel(request):
    users = User.objects.filter(is_superuser=False).select_related('profile')
    groups = Group.objects.all().prefetch_related('members')
    return render(request, 'flights/admin_panel.html', {
        'users': users,
        'groups': groups,
    })

@login_required
@user_passes_test(is_admin)
@csrf_exempt
def create_group(request):
    if request.method == 'POST':
        data = json.loads(request.body)
        name = data.get('name')
        if Group.objects.filter(name=name).exists():
            return JsonResponse({'success': False, 'error': 'Группа с таким названием уже существует'})
        group = Group.objects.create(name=name, created_by=request.user)
        return JsonResponse({'success': True, 'group_id': group.id})
    return JsonResponse({'success': False, 'error': 'Method not allowed'})

@login_required
@user_passes_test(is_admin)
@csrf_exempt
def delete_group(request, group_id):
    if request.method == 'DELETE':
        group = get_object_or_404(Group, id=group_id)
        group.delete()
        return JsonResponse({'success': True})
    return JsonResponse({'success': False})

def about(request):
    return render(request, 'flights/about.html')