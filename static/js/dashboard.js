// dashboard.js - основная логика
document.addEventListener('DOMContentLoaded', function() {
    setupUpload();
    setupButtons();
    updateDate();
    setInterval(updateDate, 1000);
});

function setupUpload() {
    const dropZone = document.getElementById('dropZone');
    const fileInput = document.getElementById('fileInput');
    
    if (!dropZone || !fileInput) return;
    
    dropZone.addEventListener('click', () => fileInput.click());
    
    dropZone.addEventListener('dragover', (e) => {
        e.preventDefault();
        dropZone.classList.add('dragover');
    });
    
    dropZone.addEventListener('dragleave', () => {
        dropZone.classList.remove('dragover');
    });
    
    dropZone.addEventListener('drop', (e) => {
        e.preventDefault();
        dropZone.classList.remove('dragover');
        
        const file = e.dataTransfer.files[0];
        if (file && file.name.endsWith('.xml')) {
            uploadFile(file);
        } else {
            alert('Please drop a valid XML file');
        }
    });
    
    fileInput.addEventListener('change', (e) => {
        if (e.target.files[0]) {
            uploadFile(e.target.files[0]);
        }
    });
}

function uploadFile(file) {
    const formData = new FormData();
    formData.append('file', file);
    
    // Получаем CSRF токен из куки
    const csrftoken = getCookie('csrftoken');
    
    fetch('/flights/upload/', {
        method: 'POST',
        headers: {
            'X-CSRFToken': csrftoken
        },
        body: formData
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            alert('Flight imported successfully!');
            window.location.href = data.redirect_url;
        } else {
            alert('Error: ' + data.error);
        }
    })
    .catch(error => {
        alert('Upload failed: ' + error);
    });
}

function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}

function setupButtons() {
    document.getElementById('refreshBtn')?.addEventListener('click', () => {
        window.location.reload();
    });
    
    document.getElementById('clearAllDataBtn')?.addEventListener('click', () => {
        if (confirm('⚠️ Delete ALL flight data permanently?')) {
            const csrftoken = getCookie('csrftoken');
            fetch('/flights/api/clear-all/', {
                method: 'POST',
                headers: {
                    'X-CSRFToken': csrftoken
                }
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    window.location.reload();
                }
            });
        }
    });
}

function updateDate() {
    const now = new Date();
    const day = now.getUTCDate().toString().padStart(2,'0');
    const month = now.toLocaleString('en', { month: 'short' }).toUpperCase();
    const year = now.getUTCFullYear();
    const hours = now.getUTCHours().toString().padStart(2,'0');
    const mins = now.getUTCMinutes().toString().padStart(2,'0');
    
    const dateEl = document.getElementById('currentDate');
    if (dateEl) {
        dateEl.innerText = `${day} ${month} ${year} / ${hours}:${mins} UTC`;
    }
}

// Поиск рейса через OpenSky
const searchBtn = document.getElementById('searchOpenskyBtn');
if (searchBtn) {
    console.log('OpenSky button found');
    searchBtn.addEventListener('click', function() {
        console.log('Button clicked!');
        const callsign = document.getElementById('openskyCallsign').value.trim();
        console.log('Callsign:', callsign);
        
        if (!callsign) {
            alert('Enter callsign');
            return;
        }
        
        const csrfToken = getCookie('csrftoken');
        console.log('CSRF Token:', csrfToken);
        
        fetch('/flights/api/opensky/search/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': csrfToken
            },
            body: JSON.stringify({callsign: callsign})
        })
        .then(response => {
            console.log('Response status:', response.status);
            return response.json();
        })
        .then(data => {
            console.log('Response data:', data);
            if (data.success) {
                const resultDiv = document.getElementById('openskyResult');
                const flight = data.flight;
                
                document.getElementById('openskyFlightData').innerHTML = `
                    <div><strong>Callsign:</strong> ${flight.callsign}</div>
                    <div><strong>Position:</strong> ${flight.latitude?.toFixed(4) || 'N/A'}, ${flight.longitude?.toFixed(4) || 'N/A'}</div>
                    <div><strong>Altitude:</strong> ${flight.altitude || 'N/A'} ft</div>
                    <div><strong>Speed:</strong> ${flight.speed || 'N/A'} kts</div>
                `;
                resultDiv.style.display = 'block';
            } else {
                alert('Flight not found: ' + data.error);
            }
        })
        .catch(error => {
            console.error('Fetch error:', error);
            alert('Search failed: ' + error);
        });
    });
} else {
    console.log('OpenSky button NOT found! Check HTML id="searchOpenskyBtn"');
}