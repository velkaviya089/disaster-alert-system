"""
app.py
------
Main Flask application for the Disaster Alert System.

Features handled here:
  - User registration, login, logout (session-based auth, SQLite storage)
  - Serving the dashboard page (map + live alerts)
  - API endpoints for:
      * disaster location data (JSON)
      * safe location data (JSON)
      * checking the user's live location against disaster zones
        (Haversine formula) and returning an English + Tamil alert
      * fetching the simulated "offline emergency alert" history

Run with:  python app.py
"""

import os
import json
from functools import wraps

from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash

from utils.haversine import haversine
from utils.voice_alert import speak_alert_async
from utils.offline_simulator import start_offline_simulator, get_offline_alerts

# ---------------------------------------------------------------------
# Basic configuration
# ---------------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, 'database', 'users.db')
DISASTER_DATA_PATH = os.path.join(BASE_DIR, 'data', 'disaster_locations.json')
SAFE_DATA_PATH = os.path.join(BASE_DIR, 'data', 'safe_locations.json')

# If the user is within this many kilometers of a disaster, we treat
# them as being "in danger".
DANGER_RADIUS_KM = 5

app = Flask(__name__)
# NOTE: In a real project, keep this secret key private (e.g. in an
# environment variable). For this college project, a plain string is fine.
app.secret_key = 'change-this-secret-key-for-a-real-deployment'


# ---------------------------------------------------------------------
# Database helper functions
# ---------------------------------------------------------------------
def get_db_connection():
    """Opens a new SQLite connection with dict-like row access."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Creates the database folder + users table if they don't exist yet."""
    os.makedirs(os.path.join(BASE_DIR, 'database'), exist_ok=True)
    conn = get_db_connection()
    conn.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()


def load_json(path):
    """Reads and returns the contents of a JSON file."""
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


# ---------------------------------------------------------------------
# Login-required decorator
# ---------------------------------------------------------------------
def login_required(f):
    """Blocks access to a route unless the user is logged in."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to continue.', 'error')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function


# ---------------------------------------------------------------------
# Page routes
# ---------------------------------------------------------------------
@app.route('/')
def index():
    """Landing page."""
    return render_template('index.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    """User registration page + form handling."""
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')

        # ---- Basic validation ----
        if not username or not email or not password:
            flash('All fields are required.', 'error')
            return redirect(url_for('register'))

        if password != confirm_password:
            flash('Passwords do not match.', 'error')
            return redirect(url_for('register'))

        if len(password) < 4:
            flash('Password must be at least 4 characters long.', 'error')
            return redirect(url_for('register'))

        conn = get_db_connection()
        existing_user = conn.execute(
            'SELECT id FROM users WHERE username = ? OR email = ?',
            (username, email)
        ).fetchone()

        if existing_user:
            conn.close()
            flash('That username or email is already registered.', 'error')
            return redirect(url_for('register'))

        # ---- Save the new user (password is hashed, never stored in plain text) ----
        password_hash = generate_password_hash(password)
        conn.execute(
            'INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)',
            (username, email, password_hash)
        )
        conn.commit()
        conn.close()

        flash('Registration successful! Please log in.', 'success')
        return redirect(url_for('login'))

    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    """User login page + form handling."""
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')

        conn = get_db_connection()
        user = conn.execute(
            'SELECT * FROM users WHERE username = ?', (username,)
        ).fetchone()
        conn.close()

        if user and check_password_hash(user['password_hash'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            flash(f'Welcome back, {user["username"]}!', 'success')
            return redirect(url_for('dashboard'))

        flash('Invalid username or password.', 'error')
        return redirect(url_for('login'))

    return render_template('login.html')


@app.route('/logout')
def logout():
    """Logs the current user out by clearing the session."""
    session.clear()
    flash('You have been logged out successfully.', 'success')
    return redirect(url_for('index'))


@app.route('/dashboard')
@login_required
def dashboard():
    """Main map + live alert dashboard (only for logged-in users)."""
    return render_template('dashboard.html', username=session.get('username'))


@app.route('/offline-alerts')
@login_required
def offline_alerts_page():
    """Page that shows the simulated offline emergency alert history."""
    return render_template('offline_alerts.html', username=session.get('username'))


# ---------------------------------------------------------------------
# API routes (called by JavaScript on the frontend)
# ---------------------------------------------------------------------
@app.route('/api/disasters')
@login_required
def api_disasters():
    """Returns all disaster locations as JSON, for map markers."""
    return jsonify(load_json(DISASTER_DATA_PATH))


@app.route('/api/safe-locations')
@login_required
def api_safe_locations():
    """Returns all safe locations as JSON, for map markers."""
    return jsonify(load_json(SAFE_DATA_PATH))


@app.route('/api/check-location', methods=['POST'])
@login_required
def check_location():
    """
    Receives the user's live latitude/longitude from the browser,
    calculates distance to every disaster using the Haversine formula,
    and returns whether the user is in danger - plus the nearest safe
    location if so.
    """
    data = request.get_json()
    if not data or 'lat' not in data or 'lng' not in data:
        return jsonify({'error': 'lat and lng are required'}), 400

    user_lat = float(data['lat'])
    user_lng = float(data['lng'])

    disasters = load_json(DISASTER_DATA_PATH)
    safe_locations = load_json(SAFE_DATA_PATH)

    # ---- Step 1: find the nearest disaster to the user ----
    nearest_disaster = None
    nearest_disaster_distance = None

    for disaster in disasters:
        distance = haversine(user_lat, user_lng, disaster['lat'], disaster['lng'])
        if nearest_disaster_distance is None or distance < nearest_disaster_distance:
            nearest_disaster_distance = distance
            nearest_disaster = disaster

    in_danger = (
        nearest_disaster_distance is not None
        and nearest_disaster_distance <= DANGER_RADIUS_KM
    )

    result = {
        'in_danger': in_danger,
        'user_location': {'lat': user_lat, 'lng': user_lng},
        'nearest_disaster': nearest_disaster,
        'nearest_disaster_distance_km': (
            round(nearest_disaster_distance, 2) if nearest_disaster_distance is not None else None
        ),
    }

    if in_danger:
        # ---- Step 2: find the nearest SAFE location ----
        nearest_safe = None
        nearest_safe_distance = None

        for safe in safe_locations:
            distance = haversine(user_lat, user_lng, safe['lat'], safe['lng'])
            if nearest_safe_distance is None or distance < nearest_safe_distance:
                nearest_safe_distance = distance
                nearest_safe = safe

        result['nearest_safe_location'] = nearest_safe
        result['nearest_safe_distance_km'] = (
            round(nearest_safe_distance, 2) if nearest_safe_distance is not None else None
        )

        # ---- Step 3: build bilingual alert messages ----
        result['message_en'] = (
            f"EMERGENCY! You are {round(nearest_disaster_distance, 2)} km from "
            f"{nearest_disaster['name']} ({nearest_disaster['type']}). "
            f"Move to safety immediately!"
        )
        result['message_ta'] = (
            f"அவசரநிலை! நீங்கள் {nearest_disaster['name']} இடத்திலிருந்து "
            f"{round(nearest_disaster_distance, 2)} கிமீ தொலைவில் உள்ளீர்கள். "
            f"உடனடியாக பாதுகாப்பான இடத்திற்குச் செல்லவும்!"
        )

        # ---- Step 4: play a server-side voice alert (pyttsx3) ----
        speak_alert_async(result['message_en'])

    else:
        result['message_en'] = "You Are Safe"
        result['message_ta'] = "நீங்கள் பாதுகாப்பாக உள்ளீர்கள்"

    return jsonify(result)


@app.route('/api/offline-alerts')
@login_required
def api_offline_alerts():
    """Returns the simulated offline emergency alert history as JSON."""
    return jsonify(get_offline_alerts())


# ---------------------------------------------------------------------
# App entry point
# ---------------------------------------------------------------------
if __name__ == '__main__':
    init_db()                    # Make sure the SQLite DB + table exist
    start_offline_simulator()    # Start the simulated offline alert thread
    app.run(debug=True)
