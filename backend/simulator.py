
import random
from datetime import datetime


# ==========================================================
# CAMPUS CONFIGURATION
# ==========================================================

TANK_CAPACITY_L = 5000
TANK_HEIGHT_CM = 200

TARIFF = 8
OPERATING_HOURS = 8

WATER_MODE = "normal"

LOW_WATER_THRESHOLD = 30
HIGH_WATER_THRESHOLD = 90
SUDDEN_DROP_THRESHOLD = 1.5

LIGHT_THRESHOLD_LUX = 300

last_water_change = 0.0


# ==========================================================
# CLASSROOM CONFIGURATION
# ==========================================================

ROOMS = [
    {
        "id": "C1",
        "name": "Classroom 1",
        "type": "Classroom",
        "occupied": 1,
        "lux": 180,
        "lights_on": 1,
        "load_w": 400
    },
    {
        "id": "C2",
        "name": "Classroom 2",
        "type": "Classroom",
        "occupied": 0,
        "lux": 350,
        "lights_on": 0,
        "load_w": 400
    },
    {
        "id": "C3",
        "name": "Classroom 3",
        "type": "Classroom",
        "occupied": 1,
        "lux": 220,
        "lights_on": 1,
        "load_w": 400
    },
    {
        "id": "L1",
        "name": "Laboratory 1",
        "type": "Laboratory",
        "occupied": 1,
        "lux": 150,
        "lights_on": 1,
        "load_w": 600
    },
    {
        "id": "L2",
        "name": "Laboratory 2",
        "type": "Laboratory",
        "occupied": 0,
        "lux": 400,
        "lights_on": 0,
        "load_w": 600
    }
]


# ==========================================================
# WATER TANK INITIAL STATE
# ==========================================================

tank_percent = 68.0


# ==========================================================
# AUTOMATIC CLASSROOM LIGHTING
# ==========================================================

def apply_lighting_rule(room):

    if not room["occupied"]:

        room["lights_on"] = 0
        room["lighting_reason"] = "Room is unoccupied"

    elif room["lux"] < LIGHT_THRESHOLD_LUX:

        room["lights_on"] = 1
        room["lighting_reason"] = "Occupied and insufficient daylight"

    else:

        room["lights_on"] = 0
        room["lighting_reason"] = "Sufficient daylight available"


def update_all_lighting():

    for room in ROOMS:
        apply_lighting_rule(room)


# ==========================================================
# WATER ALERT GENERATION
# ==========================================================

def get_water_alerts():

    alerts = []

    if tank_percent < LOW_WATER_THRESHOLD:

        alerts.append({
            "type": "low_water",
            "severity": "critical",
            "title": "Low water level",
            "message": (
                f"Tank level is {round(tank_percent, 1)}%. "
                "Refilling is recommended."
            ),
            "level": round(tank_percent, 1)
        })

    elif tank_percent > HIGH_WATER_THRESHOLD:

        alerts.append({
            "type": "high_water",
            "severity": "warning",
            "title": "Tank nearly full",
            "message": (
                f"Tank level is {round(tank_percent, 1)}%. "
                "Stop refilling to avoid overflow."
            ),
            "level": round(tank_percent, 1)
        })

    if last_water_change <= -SUDDEN_DROP_THRESHOLD:

        alerts.append({
            "type": "sudden_drop",
            "severity": "critical",
            "title": "Sudden water-level drop",
            "message": (
                "Water level dropped rapidly during the "
                "last five-second update. Please investigate."
            ),
            "change": round(last_water_change, 2)
        })

    return alerts


# ==========================================================
# GET WATER TANK DETAILS
# ==========================================================

def get_tank():

    depth_cm = TANK_HEIGHT_CM * tank_percent / 100

    distance_cm = TANK_HEIGHT_CM - depth_cm

    litres = TANK_CAPACITY_L * tank_percent / 100

    return {
        "percent": round(tank_percent, 1),
        "litres": round(litres),
        "capacity_litres": TANK_CAPACITY_L,
        "depth_cm": round(depth_cm, 1),
        "distance_cm": round(distance_cm, 1),
        "height_cm": TANK_HEIGHT_CM,
        "mode": WATER_MODE
    }


# ==========================================================
# MANUAL TANK LEVEL CONTROL
# ==========================================================

def set_tank(percent):

    global tank_percent, last_water_change

    old_level = tank_percent

    tank_percent = max(
        0,
        min(100, float(percent))
    )

    last_water_change = tank_percent - old_level

    return get_tank()


# ==========================================================
# WATER SIMULATION MODE CONTROL
# ==========================================================

def set_water_mode(mode):

    global WATER_MODE

    allowed_modes = [
        "normal",
        "heavy",
        "refill",
        "sudden_drop",
        "paused"
    ]

    if mode not in allowed_modes:

        raise ValueError(
            "Invalid water mode. Choose: "
            + ", ".join(allowed_modes)
        )

    WATER_MODE = mode

    return get_tank()


# ==========================================================
# CLASSROOM CONTROL
# ==========================================================

def set_room(room_id, updates):

    for room in ROOMS:

        if room["id"] == room_id:

            if "occupied" in updates:

                room["occupied"] = int(
                    bool(updates["occupied"])
                )

            if "lux" in updates:

                room["lux"] = max(
                    0,
                    min(1000, float(updates["lux"]))
                )

            # Apply automatic lighting immediately.
            apply_lighting_rule(room)

            return room

    return None


# ==========================================================
# WATER LEVEL SIMULATION
# ==========================================================

def update_water():

    global tank_percent, last_water_change

    if WATER_MODE == "normal":

        change = -random.uniform(0.05, 0.15)

    elif WATER_MODE == "heavy":

        change = -random.uniform(0.35, 0.65)

    elif WATER_MODE == "refill":

        change = random.uniform(0.6, 1.0)

    elif WATER_MODE == "sudden_drop":

        change = -random.uniform(2.0, 4.0)

    else:

        change = 0

    old_level = tank_percent

    tank_percent += change

    tank_percent = max(
        0,
        min(100, tank_percent)
    )

    last_water_change = tank_percent - old_level


# ==========================================================
# CLASSROOM SENSOR SIMULATION
# ==========================================================

def update_rooms():

    for room in ROOMS:

        lux_change = random.uniform(-12, 12)

        room["lux"] = max(
            0,
            min(1000, room["lux"] + lux_change)
        )

        # Recalculate lighting after sensor changes.
        apply_lighting_rule(room)


# ==========================================================
# SIMULATION TICK
# ==========================================================

def tick():

    update_water()

    update_rooms()

    return snapshot()


# ==========================================================
# COMPLETE CAMPUS SNAPSHOT
# ==========================================================

def snapshot():

    update_all_lighting()

    return {
        "project": "AwaazTwin",

        "timestamp": datetime.now().astimezone().isoformat(
            timespec="seconds"
        ),

        "simulation": True,

        "rooms": ROOMS,

        "tank": get_tank(),

        "alerts": get_water_alerts(),

        "settings": {
            "tank_capacity_litres": TANK_CAPACITY_L,
            "tank_height_cm": TANK_HEIGHT_CM,
            "tariff": TARIFF,
            "operating_hours": OPERATING_HOURS,
            "lighting_threshold_lux": LIGHT_THRESHOLD_LUX,
            "low_water_threshold": LOW_WATER_THRESHOLD,
            "high_water_threshold": HIGH_WATER_THRESHOLD
        }
    }

