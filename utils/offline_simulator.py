"""
offline_simulator.py
---------------------
SIMULATED "offline" emergency broadcast feature.

REAL emergency broadcast systems (like the government's Cell Broadcast /
Emergency Alert System) can push SMS-like alerts to every phone in a
disaster area even without internet - but that requires direct access
to telecom towers and government infrastructure. A college mini-project
cannot (and should not try to) access real telecom systems.

So, for demo purposes, this module SIMULATES that behaviour:
  - A background thread "wakes up" every N seconds (as if it were a
    telecom tower broadcasting an alert).
  - It picks a random disaster from our sample data and writes a
    "simulated SMS" entry into data/offline_alerts.json.
  - This keeps running EVEN IF NO BROWSER TAB IS OPEN, because it is a
    background thread inside the Flask server process - just like how,
    in real life, the broadcast happens whether or not you have your
    banking app open.
  - The dashboard/offline-alerts page then reads this file and displays
    "Alerts you may have missed while offline", which is exactly what a
    real Emergency Alert System notification history would look like.
"""

import threading
import time
import json
import os
import random
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DISASTER_DATA_PATH = os.path.join(BASE_DIR, 'data', 'disaster_locations.json')
OFFLINE_ALERTS_PATH = os.path.join(BASE_DIR, 'data', 'offline_alerts.json')

# How often (in seconds) the simulator generates a new "broadcast" alert.
SIMULATION_INTERVAL_SECONDS = 30


def _load_disasters():
    with open(DISASTER_DATA_PATH, 'r', encoding='utf-8') as f:
        return json.load(f)


def _read_alerts():
    if not os.path.exists(OFFLINE_ALERTS_PATH):
        return []
    try:
        with open(OFFLINE_ALERTS_PATH, 'r', encoding='utf-8') as f:
            return json.load(f)
    except (json.JSONDecodeError, FileNotFoundError):
        return []


def _write_alerts(alerts):
    with open(OFFLINE_ALERTS_PATH, 'w', encoding='utf-8') as f:
        json.dump(alerts, f, ensure_ascii=False, indent=2)


def get_offline_alerts():
    """Public function used by Flask routes to fetch the alert history."""
    alerts = _read_alerts()
    # Show the newest alerts first
    return list(reversed(alerts))


def _simulator_loop():
    """The background loop that keeps generating simulated alerts."""
    while True:
        try:
            disasters = _load_disasters()
            if disasters:
                chosen = random.choice(disasters)
                alerts = _read_alerts()

                new_alert = {
                    "id": len(alerts) + 1,
                    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "disaster_name": chosen["name"],
                    "disaster_type": chosen["type"],
                    "message_en": (
                        f"[SIMULATED OFFLINE SMS] Emergency Alert: "
                        f"{chosen['type']} reported near {chosen['name']}. "
                        f"Stay alert and follow local safety instructions."
                    ),
                    "message_ta": (
                        f"[சிமுலேஷன் SMS] அவசர எச்சரிக்கை: "
                        f"{chosen['name']} அருகில் {chosen['type']} "
                        f"பதிவாகியுள்ளது. எச்சரிக்கையாக இருங்கள்."
                    ),
                }

                alerts.append(new_alert)
                # Keep only the last 50 alerts so the file doesn't grow forever
                alerts = alerts[-50:]
                _write_alerts(alerts)

                print(f"[Offline Simulator] New broadcast generated: {new_alert['message_en']}")
        except Exception as error:
            print(f"[Offline Simulator] Error: {error}")

        time.sleep(SIMULATION_INTERVAL_SECONDS)


def start_offline_simulator():
    """
    Call this once when the Flask app starts. It launches the simulator
    loop in a background (daemon) thread so it never blocks the server,
    and stops automatically when the server stops.
    """
    thread = threading.Thread(target=_simulator_loop, daemon=True)
    thread.start()
    print("[Offline Simulator] Started - simulating offline emergency broadcasts every "
          f"{SIMULATION_INTERVAL_SECONDS} seconds.")
