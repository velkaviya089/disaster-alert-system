<<<<<<< HEAD
# 🌍 Disaster Alert System (Flask + SQLite + Google Maps)

A beginner-friendly, fully local **college mini project** that detects a
user's live location, checks it against nearby disaster zones using the
**Haversine formula**, and shows a bilingual (English + Tamil) emergency
alert with the nearest safe location and route — plus a simulated
"offline emergency broadcast" feature.

No Firebase. No cloud database. Everything runs on your own machine using
**SQLite** (for user accounts) and **JSON files** (for disaster/safe
location data).

---

## ✨ Features

- 🔐 User **Register / Login / Logout** (SQLite database, hashed passwords)
- 📍 **Live location detection** using the Browser Geolocation API
- 🗺️ **Google Maps** showing:
  - 🔵 Blue marker = your live location
  - 🔴 Red markers = disaster zones
  - 🟢 Green markers = safe locations/shelters
- 📐 **Haversine formula** (calculated in Python on the backend) to find
  real-world distance between you and every disaster zone
- 🚨 If you are within **5 km** of a disaster:
  - Red emergency alert box in **English + Tamil**
  - Distance to the nearest safe location
  - Safest route drawn on the map (Google Directions API)
  - Browser push **notification**
  - Spoken **voice alert** (via `pyttsx3`, played on the server machine)
- ✅ If you are safe: a green **"You Are Safe"** message
- 📡 **Simulated offline emergency alert** system (see note below)
- 📱 Fully **responsive** frontend (HTML/CSS/JS, no framework needed)

---

## 📁 Folder Structure

```
disaster_alert_system/
│
├── app.py                     # Main Flask application (routes + API)
├── requirements.txt           # Python dependencies
├── README.md                  # This file
│
├── database/
│   ├── init_db.py             # Optional standalone DB setup script
│   └── users.db               # SQLite database (auto-created on first run)
│
├── data/
│   ├── disaster_locations.json  # Sample disaster zone data
│   ├── safe_locations.json      # Sample safe shelter data
│   └── offline_alerts.json      # Auto-generated simulated alert log
│
├── utils/
│   ├── __init__.py
│   ├── haversine.py           # Haversine distance formula
│   ├── voice_alert.py         # pyttsx3 voice alert (server-side)
│   └── offline_simulator.py   # Simulated offline broadcast system
│
├── templates/
│   ├── base.html               # Shared layout (navbar, flash messages)
│   ├── index.html              # Landing page
│   ├── register.html           # Registration form
│   ├── login.html              # Login form
│   ├── dashboard.html          # Map + live alert dashboard
│   └── offline_alerts.html     # Simulated offline alert history page
│
└── static/
    ├── css/
    │   └── style.css           # All styling (responsive)
    └── js/
        └── dashboard.js        # Geolocation + Google Maps + alert logic
```

---

## 🛠️ Setup Instructions (Visual Studio Code)

### 1. Open the project
Open the `disaster_alert_system` folder in VS Code (`File > Open Folder`).

### 2. Create a virtual environment (recommended)
```bash
python -m venv venv
```
Activate it:
- **Windows:** `venv\Scripts\activate`
- **Mac/Linux:** `source venv/bin/activate`

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

> **Note on `pyttsx3`:**
> - On **Windows**, it uses the built-in SAPI5 voice — works out of the box.
> - On **macOS**, it uses NSSpeechSynthesizer — works out of the box.
> - On **Linux**, you also need `espeak` installed:
>   ```bash
>   sudo apt-get install espeak
>   ```

### 4. Add your Google Maps API Key
1. Go to [Google Cloud Console](https://console.cloud.google.com/) and create a free project.
2. Enable **"Maps JavaScript API"** and **"Directions API"**.
3. Create an API key.
4. Open `templates/dashboard.html` and replace:
   ```html
   key=YOUR_GOOGLE_MAPS_API_KEY
   ```
   with your real key.

### 5. Run the app
```bash
python app.py
```
Then open your browser at: **http://127.0.0.1:5000**

The SQLite database and tables are created **automatically** the first
time you run the app — no manual setup needed.

---

## 🚀 How to Use

1. **Register** a new account, then **Login**.
2. On the **Dashboard**, allow location access when your browser asks.
3. Your location appears as a **blue marker**, with disaster zones (red)
   and safe shelters (green) around it.
4. If you're within 5 km of any disaster zone:
   - A red alert banner appears in English + Tamil
   - The nearest safe shelter + distance is shown
   - The safest route is drawn on the map
   - A browser notification pops up (click **"Enable Browser
     Notifications"** first, once per browser)
   - You'll hear a spoken alert from your computer's speakers
5. Otherwise, you'll see a green **"You Are Safe"** message.
6. Visit the **Offline Alerts** page to see the simulated emergency
   broadcast history.

---

## 📡 About the "Offline" Alert Simulation

Real emergency broadcast systems (like government Cell Broadcast / SMS
alerts) can reach every phone in a disaster zone **without internet**,
because they use direct telecom tower signals — infrastructure that only
telecom companies and governments can access.

Since a college project cannot access real telecom systems, this project
**simulates** that behavior:

- A background thread inside `app.py` (see `utils/offline_simulator.py`)
  runs continuously **as long as the Flask server is running** — even if
  no browser tab is open — and generates a new simulated "emergency SMS"
  every 30 seconds, saved to `data/offline_alerts.json`.
- The **Offline Alerts** page displays this history, representing what a
  real phone's alert/notification log might look like after receiving
  broadcasts while offline.

This is clearly a **simulation for demonstration purposes only**, and the
README/code comments make this limitation explicit, as required for an
honest academic project.

---

## ⚠️ Important Notes & Limitations

- **Passwords** are hashed using Werkzeug's `generate_password_hash` — never stored in plain text.
- **Voice alerts (`pyttsx3`)** play on the **server machine's speakers**, not the visitor's phone/browser. This is fine for a local demo on your own laptop.
- **Disaster & safe location data** are sample/demo data in `data/*.json` — edit these files to add your own coordinates for testing.
- **Google Maps API key** must be added for the map to load (a free tier is available from Google).
- This project is a **college mini project / educational demo** and is **not** a substitute for real government emergency alert systems.

---

## 🔧 Tech Stack

| Layer      | Technology                                   |
|------------|-----------------------------------------------|
| Backend    | Python, Flask                                  |
| Database   | SQLite (users), JSON files (disaster/safe data)|
| Frontend   | HTML5, CSS3, Vanilla JavaScript                |
| Maps       | Google Maps JavaScript API + Directions API    |
| Location   | Browser Geolocation API                        |
| Voice      | pyttsx3 (offline text-to-speech)               |
| Distance   | Haversine formula (implemented from scratch)   |

---

## 📄 License
This project is created for educational purposes as part of a college
mini project. Feel free to use, modify, and extend it for learning.
=======
# disaster-alert-system
>>>>>>> 58dd5c9d15c838baf67bf573029309d25e1c81c6
