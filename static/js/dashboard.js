/* ==========================================================================
   dashboard.js
   --------------------------------------------------------------------------
   Handles everything on the dashboard page:
     1. Getting the user's live location (Browser Geolocation API)
     2. Drawing the Google Map with 3 marker colors (user / disaster / safe)
     3. Calling our Flask API to check danger (Haversine formula is done
        on the SERVER - this file just sends coordinates and shows results)
     4. Showing the safest route to the nearest safe location
     5. Browser push notifications
   ========================================================================== */

let map;                  // the Google Map object
let userMarker;           // marker representing the user's live location
let directionsService;    // used to calculate the safest route
let directionsRenderer;   // used to draw the route on the map
let disasterMarkers = []; // keeps track of all disaster markers
let safeMarkers = [];     // keeps track of all safe location markers
let watchId = null;       // id returned by watchPosition, used to stop tracking

/**
 * initMap() is called automatically by the Google Maps script tag
 * (see dashboard.html -> callback=initMap)
 */
function initMap() {
    // Default center (used only until we get the real location)
    const defaultCenter = { lat: 13.0500, lng: 80.2500 };

    map = new google.maps.Map(document.getElementById('map'), {
        center: defaultCenter,
        zoom: 12,
    });

    directionsService = new google.maps.DirectionsService();
    directionsRenderer = new google.maps.DirectionsRenderer({ suppressMarkers: true });
    directionsRenderer.setMap(map);

    // Load disaster + safe location markers (these don't change often)
    loadDisasterMarkers();
    loadSafeLocationMarkers();

    // Start tracking the user's live location
    startLocationTracking();
}

/* ---------------------------------------------------------------------
   1. Fetch and display disaster + safe locations as map markers
   --------------------------------------------------------------------- */
async function loadDisasterMarkers() {
    try {
        const response = await fetch('/api/disasters');
        const disasters = await response.json();

        disasters.forEach(d => {
            const marker = new google.maps.Marker({
                position: { lat: d.lat, lng: d.lng },
                map: map,
                title: `${d.name} (${d.type} - ${d.severity})`,
                icon: {
                    path: google.maps.SymbolPath.CIRCLE,
                    scale: 9,
                    fillColor: '#dc2626',   // red = disaster
                    fillOpacity: 1,
                    strokeColor: '#7f1d1d',
                    strokeWeight: 2,
                },
            });
            disasterMarkers.push(marker);
        });
    } catch (error) {
        console.error('Failed to load disaster locations:', error);
    }
}

async function loadSafeLocationMarkers() {
    try {
        const response = await fetch('/api/safe-locations');
        const safeLocations = await response.json();

        safeLocations.forEach(s => {
            const marker = new google.maps.Marker({
                position: { lat: s.lat, lng: s.lng },
                map: map,
                title: `${s.name} (Capacity: ${s.capacity})`,
                icon: {
                    path: google.maps.SymbolPath.CIRCLE,
                    scale: 9,
                    fillColor: '#16a34a',   // green = safe
                    fillOpacity: 1,
                    strokeColor: '#14532d',
                    strokeWeight: 2,
                },
            });
            safeMarkers.push(marker);
        });
    } catch (error) {
        console.error('Failed to load safe locations:', error);
    }
}

/* ---------------------------------------------------------------------
   2. Browser Geolocation API - get and watch the user's live position
   --------------------------------------------------------------------- */
function startLocationTracking() {
    const statusBox = document.getElementById('status-box');

    if (!('geolocation' in navigator)) {
        statusBox.className = 'status-box status-danger';
        statusBox.innerHTML = '<p>❌ Geolocation is not supported by your browser.</p>';
        return;
    }

    const options = { enableHighAccuracy: true, timeout: 10000, maximumAge: 0 };

    // Get the position once immediately...
    navigator.geolocation.getCurrentPosition(handlePosition, handlePositionError, options);

    // ...and then keep watching for live updates as the user moves.
    watchId = navigator.geolocation.watchPosition(handlePosition, handlePositionError, options);
}

function handlePositionError(error) {
    const statusBox = document.getElementById('status-box');
    statusBox.className = 'status-box status-danger';
    statusBox.innerHTML = `<p>❌ Could not get your location: ${error.message}. Please allow location access and click "Refresh My Location".</p>`;
}

function handlePosition(position) {
    const lat = position.coords.latitude;
    const lng = position.coords.longitude;

    updateUserMarker(lat, lng);
    checkDangerWithBackend(lat, lng);
}

/* ---------------------------------------------------------------------
   3. Show/update the user's marker on the map (blue)
   --------------------------------------------------------------------- */
function updateUserMarker(lat, lng) {
    const position = { lat, lng };

    if (!userMarker) {
        userMarker = new google.maps.Marker({
            position: position,
            map: map,
            title: 'You are here',
            icon: {
                path: google.maps.SymbolPath.CIRCLE,
                scale: 10,
                fillColor: '#2563eb',   // blue = user
                fillOpacity: 1,
                strokeColor: '#1e3a8a',
                strokeWeight: 2,
            },
        });
        map.setCenter(position);
        map.setZoom(13);
    } else {
        userMarker.setPosition(position);
    }
}

/* ---------------------------------------------------------------------
   4. Send coordinates to Flask backend, which runs the Haversine
      formula and tells us if we are in danger
   --------------------------------------------------------------------- */
async function checkDangerWithBackend(lat, lng) {
    const statusBox = document.getElementById('status-box');

    try {
        const response = await fetch('/api/check-location', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ lat, lng }),
        });

        const result = await response.json();

        if (result.in_danger) {
            showDangerAlert(result);
        } else {
            showSafeStatus(result);
        }
    } catch (error) {
        statusBox.className = 'status-box status-danger';
        statusBox.innerHTML = '<p>❌ Could not reach the server to check your location.</p>';
        console.error(error);
    }
}

/* ---------------------------------------------------------------------
   5. Display results: green "You Are Safe" OR red emergency alert
   --------------------------------------------------------------------- */
function showSafeStatus(result) {
    const statusBox = document.getElementById('status-box');
    const alertBox = document.getElementById('alert-box');

    alertBox.style.display = 'none';
    directionsRenderer.setDirections({ routes: [] }); // clear any old route

    statusBox.className = 'status-box status-safe';
    statusBox.innerHTML = `
        <p>✅ You Are Safe. Nearest disaster zone
        (${result.nearest_disaster ? result.nearest_disaster.name : 'N/A'})
        is ${result.nearest_disaster_distance_km} km away.</p>
    `;
}

function showDangerAlert(result) {
    const statusBox = document.getElementById('status-box');
    const alertBox = document.getElementById('alert-box');

    statusBox.className = 'status-box status-danger';
    statusBox.innerHTML = '<p>🚨 DANGER ZONE DETECTED - see alert below.</p>';

    alertBox.style.display = 'block';
    document.getElementById('alert-message-en').textContent = '🚨 ' + result.message_en;
    document.getElementById('alert-message-ta').textContent = result.message_ta;

    const safe = result.nearest_safe_location;
    document.getElementById('alert-details').innerHTML = safe
        ? `Nearest safe location: <strong>${safe.name}</strong> (${result.nearest_safe_distance_km} km away)`
        : 'No safe location data available.';

    // Draw the safest route to the nearest safe location
    if (safe && userMarker) {
        drawRouteToSafety(userMarker.getPosition(), { lat: safe.lat, lng: safe.lng });
    }

    // Send a browser (desktop/mobile) notification
    sendBrowserNotification(result.message_en);
}

/* ---------------------------------------------------------------------
   6. Draw the safest route using the Directions API
   --------------------------------------------------------------------- */
function drawRouteToSafety(origin, destination) {
    directionsService.route(
        {
            origin: origin,
            destination: destination,
            travelMode: google.maps.TravelMode.DRIVING,
        },
        (response, status) => {
            if (status === 'OK') {
                directionsRenderer.setDirections(response);
            } else {
                console.warn('Directions request failed:', status);
            }
        }
    );
}

/* ---------------------------------------------------------------------
   7. Browser Notification API
   --------------------------------------------------------------------- */
function sendBrowserNotification(message) {
    if (!('Notification' in window)) {
        return; // browser does not support notifications
    }

    if (Notification.permission === 'granted') {
        new Notification('🚨 Disaster Alert!', { body: message });
    }
    // If permission has not been granted, the user must click the
    // "Enable Browser Notifications" button first (see below).
}

/* ---------------------------------------------------------------------
   8. Button event listeners
   --------------------------------------------------------------------- */
document.addEventListener('DOMContentLoaded', () => {
    const refreshBtn = document.getElementById('refresh-location-btn');
    const notifyBtn = document.getElementById('enable-notifications-btn');

    if (refreshBtn) {
        refreshBtn.addEventListener('click', () => {
            navigator.geolocation.getCurrentPosition(handlePosition, handlePositionError, {
                enableHighAccuracy: true,
                timeout: 10000,
                maximumAge: 0,
            });
        });
    }

    if (notifyBtn) {
        notifyBtn.addEventListener('click', () => {
            if (!('Notification' in window)) {
                alert('This browser does not support notifications.');
                return;
            }
            Notification.requestPermission().then(permission => {
                if (permission === 'granted') {
                    new Notification('✅ Notifications Enabled', {
                        body: 'You will now receive disaster alerts as browser notifications.',
                    });
                }
            });
        });
    }
});
