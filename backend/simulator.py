import random
from datetime import datetime

TANK_CAPACITY_L = 5000
TANK_HEIGHT_CM = 200
TARIFF = 8
OPERATING_HOURS = 8

ROOMS = [
    {"id": "C1", "name": "Classroom 1", "type": "Classroom", "load_w": 400, "occupied": True, "lux": 360.0, "lights_on": True},
    {"id": "C2", "name": "Classroom 2", "type": "Classroom", "load_w": 400, "occupied": False, "lux": 180.0, "lights_on": True},
    {"id": "C3", "name": "Classroom 3", "type": "Classroom", "load_w": 400, "occupied": True, "lux": 420.0, "lights_on": True},
    {"id": "L1", "name": "Laboratory 1", "type": "Laboratory", "load_w": 600, "occupied": True, "lux": 510.0, "lights_on": True},
    {"id": "L2", "name": "Laboratory 2", "type": "Laboratory", "load_w": 600, "occupied": False, "lux": 220.0, "lights_on": False},
]
tank_percent = 68.0
last_alert_keys = set()

def get_tank():
    litres = round(TANK_CAPACITY_L * tank_percent / 100)
    depth_cm = round(TANK_HEIGHT_CM * tank_percent / 100, 1)
    distance_cm = round(TANK_HEIGHT_CM - depth_cm, 1)
    return {
        "percent": round(tank_percent, 1),
        "litres": litres,
        "capacity_litres": TANK_CAPACITY_L,
        "depth_cm": depth_cm,
        "distance_cm": distance_cm,
        "height_cm": TANK_HEIGHT_CM
    }

def set_tank(percent):
    global tank_percent
    tank_percent = max(0, min(100, float(percent)))
    return get_tank()

def set_room(room_id, updates):
    room = next((r for r in ROOMS if r["id"] == room_id), None)
    if not room:
        return None
    for key in ("occupied", "lux", "lights_on"):
        if key in updates and updates[key] is not None:
            room[key] = updates[key]
    return room

def tick():
    # Small drift makes the simulated telemetry feel live without randomising user-selected states.
    global tank_percent
    tank_percent = max(0, min(100, tank_percent + random.uniform(-0.25, 0.08)))
    for room in ROOMS:
        room["lux"] = round(max(20, min(1000, room["lux"] + random.uniform(-12, 12))), 1)
    return snapshot()

def snapshot():
    return {
        "project": "AwaazTwin",
        "timestamp": datetime.now().astimezone().isoformat(timespec="seconds"),
        "simulation": True,
        "rooms": [dict(r) for r in ROOMS],
        "tank": get_tank(),
        "settings": {
            "tariff": TARIFF,
            "operating_hours": OPERATING_HOURS,
            "tank_capacity_litres": TANK_CAPACITY_L,
            "tank_height_cm": TANK_HEIGHT_CM
        }
    }
