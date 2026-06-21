// map.js - карта с фильтрацией по месяцам + бегущий огонёк
let flightMap;
let activeRoutes = [];
let airportMarkers = []; // Массив для хранения маркеров аэропортов

document.addEventListener('DOMContentLoaded', function() {
    console.log('Загрузка карты...');
    initFlightMap();
});

function initFlightMap() {
    const mapElement = document.getElementById('map');
    if (!mapElement) {
        console.error('Элемент #map не найден');
        return;
    }
    
    flightMap = L.map('map').setView([55.972, 37.415], 5);
    
    L.tileLayer('https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png', {
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
        maxZoom: 19
    }).addTo(flightMap);
    
    L.control.scale({ imperial: true, metric: true }).addTo(flightMap);
    
    console.log('Карта создана, загружаем маршруты...');
    loadFlightRoutes();
    
    document.getElementById('resetMapBtn')?.addEventListener('click', function() {
        flightMap.setView([55.972, 37.415], 5);
    });
    
    document.getElementById('showAllRoutesBtn')?.addEventListener('click', function() {
        if (activeRoutes.length > 0) {
            const bounds = L.latLngBounds([]);
            activeRoutes.forEach(route => {
                if (route.points) {
                    route.points.forEach(p => bounds.extend(p));
                }
            });
            flightMap.fitBounds(bounds, { padding: [50, 50] });
        }
    });
}

// Класс для маршрута с бегущим огоньком
class AnimatedRoute {
    constructor(map, points, callsign, origin, dest, flightDate) {
        this.map = map;
        this.points = points;
        this.callsign = callsign;
        this.origin = origin;
        this.dest = dest;
        this.flightDate = flightDate;
        this.currentIndex = 0;
        this.animationActive = false;
        this.animationId = null;
        
        // Серая линия
        this.grayLine = L.polyline(points, {
            color: '#AAAAAA',
            weight: 4,
            opacity: 0.85,
            lineCap: 'round',
            interactive: true
        }).addTo(map);
        
        // Оранжевый огонёк (не интерактивный)
        this.runner = L.circleMarker(points[0], {
            radius: 8,
            color: '#FFAA00',
            fillColor: '#FF6600',
            fillOpacity: 1,
            weight: 2,
            opacity: 0,
            interactive: false,
            bubblingMouseEvents: false
        }).addTo(map);
        
        // События
        this.grayLine.on('mouseover', () => this.startAnimation());
        this.grayLine.on('mouseout', () => this.stopAnimation());
        this.grayLine.on('click', () => this.showPopup());
    }
    
    startAnimation() {
        if (this.animationActive) return;
        this.animationActive = true;
        
        this.runner.setStyle({ opacity: 1 });
        this.grayLine.setStyle({ opacity: 0.3 });
        
        let lastTime = 0;
        const speed = 80;
        
        const animate = (currentTime) => {
            if (!this.animationActive) return;
            
            if (!lastTime) {
                lastTime = currentTime;
                this.animationId = requestAnimationFrame(animate);
                return;
            }
            
            const delta = currentTime - lastTime;
            
            if (delta >= speed) {
                this.currentIndex++;
                lastTime = currentTime;
                
                if (this.currentIndex >= this.points.length) {
                    this.currentIndex = 0;
                }
                
                this.runner.setLatLng(this.points[this.currentIndex]);
            }
            
            this.animationId = requestAnimationFrame(animate);
        };
        
        this.animationId = requestAnimationFrame(animate);
    }
    
    stopAnimation() {
        this.animationActive = false;
        
        if (this.animationId) {
            cancelAnimationFrame(this.animationId);
            this.animationId = null;
        }
        
        this.runner.setStyle({ opacity: 0 });
        this.grayLine.setStyle({ opacity: 0.85 });
        this.currentIndex = 0;
        this.runner.setLatLng(this.points[0]);
    }
    
    showPopup() {
        const midPoint = this.points[Math.floor(this.points.length / 2)];
        L.popup()
            .setLatLng(midPoint)
            .setContent(`
                <b> ${this.callsign}</b><br>
                 ${this.origin} → 🛬 ${this.dest}<br>
                 ${this.flightDate}
            `)
            .openOn(this.map);
    }
    
    remove() {
        this.stopAnimation();
        this.map.removeLayer(this.grayLine);
        this.map.removeLayer(this.runner);
    }
}

// Функция для создания прямой линии
function getStraightLine(startLat, startLon, endLat, endLon) {
    const points = [];
    const steps = 50;
    for (let i = 0; i <= steps; i++) {
        const t = i / steps;
        const lat = startLat + (endLat - startLat) * t;
        const lon = startLon + (endLon - startLon) * t;
        points.push([lat, lon]);
    }
    return points;
}

function loadFlightRoutes() {
    // Загружаем полеты за текущий месяц
    const now = new Date();
    const year = now.getFullYear();
    const month = now.getMonth() + 1;
    const startDate = `${year}-${String(month).padStart(2, '0')}-01`;
    const lastDay = new Date(year, month, 0).getDate();
    const endDate = `${year}-${String(month).padStart(2, '0')}-${lastDay}`;
    
    fetch(`/flights/api/flights-by-month/?start_date=${startDate}&end_date=${endDate}`)
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                displayFlightsOnMap(data.flights);
            }
        })
        .catch(error => console.error('Ошибка загрузки:', error));
}

function displayFlightsOnMap(flights) {
    console.log('Отображение полетов на карте:', flights.length);
    
    // ========== ОЧИЩАЕМ ВСЕ СТАРЫЕ ДАННЫЕ ==========
    // Удаляем старые маршруты
    activeRoutes.forEach(route => route.remove());
    activeRoutes = [];
    
    // Удаляем старые маркеры аэропортов
    airportMarkers.forEach(marker => {
        if (flightMap && marker) flightMap.removeLayer(marker);
    });
    airportMarkers = [];
    
    if (flights.length === 0) {
        console.log('Нет полетов за выбранный месяц');
        return;
    }
    
    // Используем Set для уникальных аэропортов (чтобы не дублировать маркеры)
    const airportsAdded = new Set();
    
    flights.forEach((flight) => {
        const origin = flight.origin_airport;
        const dest = flight.dest_airport;
        
        if (origin && dest && origin.lat && dest.lat && origin.lat !== 0 && dest.lat !== 0) {
            const points = getStraightLine(origin.lat, origin.lon, dest.lat, dest.lon);
            
            const route = new AnimatedRoute(
                flightMap, points,
                flight.callsign,
                origin.icao_code, dest.icao_code,
                flight.flight_date
            );
            activeRoutes.push(route);
            
            // Маркер вылета (добавляем только если ещё не добавлен)
            const originKey = `${origin.lat},${origin.lon}`;
            if (!airportsAdded.has(originKey)) {
                airportsAdded.add(originKey);
                const originMarker = L.circleMarker([origin.lat, origin.lon], {
                    radius: 6, color: '#888888', weight: 2, fillColor: '#666666', fillOpacity: 0.9
                }).addTo(flightMap).bindPopup(`🛫 ${origin.icao_code}<br>${origin.name || ''}`);
                airportMarkers.push(originMarker);
            }
            
            // Маркер прибытия
            const destKey = `${dest.lat},${dest.lon}`;
            if (!airportsAdded.has(destKey)) {
                airportsAdded.add(destKey);
                const destMarker = L.circleMarker([dest.lat, dest.lon], {
                    radius: 6, color: '#FF8800', weight: 2, fillColor: '#FF6600', fillOpacity: 0.8
                }).addTo(flightMap).bindPopup(`🛬 ${dest.icao_code}<br>${dest.name || ''}<br>✈️ ${flight.callsign}<br>📅 ${flight.flight_date}`);
                airportMarkers.push(destMarker);
            }
        }
    });
    
    // Масштабируем карту под все маршруты
    if (activeRoutes.length > 0) {
        const bounds = L.latLngBounds([]);
        activeRoutes.forEach(route => {
            route.points.forEach(p => bounds.extend(p));
        });
        flightMap.fitBounds(bounds, { padding: [50, 50] });
    }
}

// Функция для обновления карты из календаря
window.refreshMapWithFlights = function(flights) {
    displayFlightsOnMap(flights);
};