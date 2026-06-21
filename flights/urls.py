from django.urls import path
from . import views

app_name = 'flights'

urlpatterns = [
    path('', views.flight_list, name='flight_list'),
    path('about/', views.about, name='about'),
    path('<int:flight_id>/', views.flight_detail, name='flight_detail'),
    path('<int:flight_id>/delete/', views.delete_flight, name='delete_flight'),
    path('api/calendar-data/', views.get_calendar_data, name='calendar_data'),
    path('api/clear-all/', views.clear_all_data, name='clear_all_data'),
    path('api/real-flights/', views.get_real_flights, name='real_flights'),
    path('api/add-real-flight/', views.add_real_flight_to_user, name='add_real_flight'),
    path('profile/', views.profile, name='profile'),
    path('api/stats-summary/', views.stats_summary, name='stats_summary'),
    path('api/flights/', views.FlightListAPI.as_view(), name='api_flights'),
    path('api/flights-by-month/', views.get_flights_by_month, name='flights_by_month'),
    path('api/search-live/', views.search_live_aircraft, name='search_live'),
path('api/tracked-aircraft/', views.get_tracked_aircraft, name='tracked_aircraft'),
path('api/stop-tracking/<int:aircraft_id>/', views.stop_tracking, name='stop_tracking'),
path('api/update-positions/', views.update_tracked_positions, name='update_positions'),
path('role-select/', views.role_select, name='role_select'),
path('login/<str:role>/', views.login_with_role, name='login_with_role'),
path('admin-panel/', views.admin_panel, name='admin_panel'),
path('manager-panel/', views.manager_panel, name='manager_panel'),
path('manager/add-flight/<int:pilot_id>/', views.manager_add_flight, name='manager_add_flight'),
path('api/create-user/', views.create_user, name='create_user'),
path('api/delete-user/<int:user_id>/', views.delete_user, name='delete_user'),
path('api/manager-add-flight/', views.manager_add_flight_api, name='manager_add_flight_api'),
path('api/create-group/', views.create_group, name='create_group'),
path('api/delete-group/<int:group_id>/', views.delete_group, name='delete_group'),
]