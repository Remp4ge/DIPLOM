// calendar.js - логика календаря с синхронизацией карты
let currentDate = new Date();
currentDate.setDate(1);

document.addEventListener('DOMContentLoaded', function() {
    renderCalendar();
    
    document.getElementById('prevMonth')?.addEventListener('click', () => {
        currentDate.setMonth(currentDate.getMonth() - 1);
        renderCalendar();
    });
    
    document.getElementById('nextMonth')?.addEventListener('click', () => {
        currentDate.setMonth(currentDate.getMonth() + 1);
        renderCalendar();
    });
});

function renderCalendar() {
    const year = currentDate.getFullYear();
    const month = currentDate.getMonth();
    const today = new Date();
    
    const monthNames = ['JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN',
                       'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC'];
    
    document.getElementById('currentMonth').innerText = `${monthNames[month]} ${year}`;
    
    // Загружаем данные с сервера
    fetch(`/flights/api/calendar-data/?year=${year}&month=${month + 1}`)
        .then(response => response.json())
        .then(flightDays => {
            drawCalendar(year, month, today, flightDays);
            
            // ========== НОВОЕ: Обновляем карту для выбранного месяца ==========
            updateMapForMonth(year, month + 1);
        })
        .catch(() => {
            drawCalendar(year, month, today, {});
            updateMapForMonth(year, month + 1);
        });
}

function drawCalendar(year, month, today, flightDays) {
    const firstDay = new Date(year, month, 1);
    const startDayOfWeek = firstDay.getDay();
    const lastDay = new Date(year, month + 1, 0);
    const daysInMonth = lastDay.getDate();
    
    const weekdays = ['S', 'M', 'T', 'W', 'T', 'F', 'S'];
    let html = '';
    
    weekdays.forEach(day => {
        html += `<div class="calendar-day-header">${day}</div>`;
    });
    
    for (let i = 0; i < startDayOfWeek; i++) {
        html += `<div class="calendar-day" style="border: none; background: transparent;"></div>`;
    }
    
    for (let d = 1; d <= daysInMonth; d++) {
        const hasFlight = flightDays[d.toString()];
        const isToday = year === today.getFullYear() && 
                       month === today.getMonth() && 
                       d === today.getDate();
        
        html += `<div class="calendar-day ${hasFlight ? 'has-flight' : ''} ${isToday ? 'today' : ''}" data-day="${d}">`;
        html += `<span class="day-number">${d}</span>`;
        html += `</div>`;
    }
    
    document.getElementById('calendarGrid').innerHTML = html;
}

// ========== НОВАЯ ФУНКЦИЯ: Обновление карты по месяцу ==========
function updateMapForMonth(year, month) {
    console.log(`📅 Обновляем карту для: ${year}-${month}`);
    
    // Создаем даты начала и конца месяца
    const startDate = `${year}-${String(month).padStart(2, '0')}-01`;
    const lastDay = new Date(year, month, 0).getDate();
    const endDate = `${year}-${String(month).padStart(2, '0')}-${lastDay}`;
    
    // Запрашиваем полеты за выбранный месяц
    fetch(`/flights/api/flights-by-month/?start_date=${startDate}&end_date=${endDate}`)
        .then(response => response.json())
        .then(data => {
            if (data.success && window.refreshMapWithFlights) {
                // Обновляем карту с новыми полетами
                window.refreshMapWithFlights(data.flights);
            }
        })
        .catch(error => console.error('Ошибка загрузки полетов:', error));
}
// Функция для обновления карты новыми полетами
window.refreshMapWithFlights = function(flights) {
    console.log('🔄 Обновление карты, получено полетов:', flights.length);
    
    // Очищаем все слои с карты (кроме базового)
    if (window.currentRouteLayers) {
        window.currentRouteLayers.forEach(layer => {
            if (flightMap && layer) flightMap.removeLayer(layer);
        });
    }
    
    window.currentRouteLayers = [];
    
    if (flights.length === 0) {
        console.log('Нет полетов за выбранный месяц');
        // Показываем сообщение на карте
        if (flightMap) {
            // Можно добавить popup или просто оставить карту пустой
            console.log('Карта пуста');
        }
        return;
    }
    
    const colors = ['#FF4B4B', '#4B9FFF', '#4BFF4B', '#FFB84B', '#9B4BFF', '#FF4B9B', '#4BFFFF', '#FF9B4B'];
    
    flights.forEach((flight, index) => {
        const origin = flight.origin_airport;
        const dest = flight.dest_airport;
        
        if (origin && dest && origin.lat && dest.lat && origin.lat !== 0 && dest.lat !== 0) {
            const color = colors[index % colors.length];
            const points = [[origin.lat, origin.lon], [dest.lat, dest.lon]];
            
            const line = L.polyline(points, {
                color: color,
                weight: 3,
                opacity: 0.7,
                lineCap: 'round'
            }).addTo(flightMap);
            
            window.currentRouteLayers.push(line);
            
            // Маркеры
            L.circleMarker([origin.lat, origin.lon], {
                radius: 6, color: '#888', weight: 2, fillColor: '#666', fillOpacity: 0.9
            }).addTo(flightMap).bindPopup(`🛫 ${origin.icao_code}<br>${origin.name || ''}`);
            
            L.circleMarker([dest.lat, dest.lon], {
                radius: 6, color: color, weight: 2, fillColor: color, fillOpacity: 0.8
            }).addTo(flightMap).bindPopup(`🛬 ${dest.icao_code}<br>${dest.name || ''}<br>✈️ ${flight.callsign}`);
            
            line.bindPopup(`✈️ ${flight.callsign}<br>📅 ${flight.flight_date}`);
        }
    });
    
    // Масштабируем карту под все маршруты
    if (window.currentRouteLayers.length > 0 && flightMap) {
        const bounds = L.latLngBounds([]);
        window.currentRouteLayers.forEach(line => {
            line.getLatLngs().forEach(p => bounds.extend(p));
        });
        flightMap.fitBounds(bounds, { padding: [50, 50] });
    }
};

// Инициализируем массив для хранения слоев
window.currentRouteLayers = [];