
import random
import time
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

# Hardware connection state
HARDWARE_ENABLED = True
HARDWARE_TIMEOUT_SECONDS = 15

C1_SOURCE = "simulation"
WATER_SOURCE = "simulation"

# Separate timers for classroom and water hardware.
last_c1_hardware_reading_time = None
last_water_hardware_reading_time = None

# Store raw Arduino LDR reading separately.
C1_LDR_RAW = None

# Physical sensor values
HARDWARE_WATER_DISTANCE = None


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
        "lights_on": 0,
        "load_w": 400,
        "source": "simulation"
    },
    {
        "id": "C2",
        "name": "Classroom 2",
        "type": "Classroom",
        "occupied": 0,
        "lux": 350,
        "lights_on": 0,
        "load_w": 400,
        "source": "simulation"
    },
    {
        "id": "C3",
        "name": "Classroom 3",
        "type": "Classroom",
        "occupied": 1,
        "lux": 220,
        "lights_on": 0,
        "load_w": 400,
        "source": "simulation"
    },
    {
        "id": "L1",
        "name": "Laboratory 1",
        "type": "Laboratory",
        "occupied": 1,
        "lux": 150,
        "lights_on": 0,
        "load_w": 600,
        "source": "simulation"
    },
    {
        "id": "L2",
        "name": "Laboratory 2",
        "type": "Laboratory",
        "occupied": 0,
        "lux": 400,
        "lights_on": 0,
        "load_w": 600,
        "source": "simulation"
    }
]


# ==========================================================
# WATER TANK INITIAL STATE
# ==========================================================

tank_percent = 68.0


# ==========================================================
# HARDWARE TIMEOUT CHECK
# ==========================================================

def check_hardware_timeout():

    global C1_SOURCE
    global WATER_SOURCE
    global C1_LDR_RAW
    global HARDWARE_WATER_DISTANCE
    global last_water_change

    current_time = time.monotonic()

    # Check classroom hardware connection.
    if (
        C1_SOURCE == "hardware"
        and last_c1_hardware_reading_time is not None
        and current_time - last_c1_hardware_reading_time
        >= HARDWARE_TIMEOUT_SECONDS
    ):

        C1_SOURCE = "simulation"
        C1_LDR_RAW = None

        c1 = next(
            room for room in ROOMS
            if room["id"] == "C1"
        )

        c1["source"] = "simulation"

    # Check water hardware connection independently.
    if (
        WATER_SOURCE == "hardware"
        and last_water_hardware_reading_time is not None
        and current_time - last_water_hardware_reading_time
        >= HARDWARE_TIMEOUT_SECONDS
    ):

        WATER_SOURCE = "simulation"
        HARDWARE_WATER_DISTANCE = None

        # Prevent an old hardware change from creating
        # a stale sudden-drop alert after fallback.
        last_water_change = 0.0


# ==========================================================
# CLASSROOM LIGHTING RECOMMENDATION
# ==========================================================

def apply_lighting_rule(room):

    # This function ONLY calculates a recommendation.
    # It never changes the actual lights_on value.

    if not room["occupied"]:

        room["recommended_lights_on"] = 0

        room["lighting_reason"] = (
            "Room is unoccupied. "
            "Lights are not required."
        )

    elif room["lux"] < LIGHT_THRESHOLD_LUX:

        room["recommended_lights_on"] = 1

        room["lighting_reason"] = (
            "Occupied and insufficient daylight. "
            "Turning lights ON is recommended."
        )

    else:

        room["recommended_lights_on"] = 0

        room["lighting_reason"] = (
            "Sufficient daylight available. "
            "Lights are not required."
        )


def update_all_lighting():

    for room in ROOMS:
        apply_lighting_rule(room)


# ==========================================================
# HARDWARE SENSOR UPDATE
# ==========================================================

def update_hardware_reading(
    motion,
    ldr_raw,
    distance_cm=None
):

    global C1_SOURCE
    global C1_LDR_RAW
    global WATER_SOURCE
    global HARDWARE_WATER_DISTANCE
    global tank_percent
    global last_water_change
    global last_c1_hardware_reading_time
    global last_water_hardware_reading_time

    # Validate raw LDR reading.
    ldr_raw = int(ldr_raw)

    if not 0 <= ldr_raw <= 1023:
        raise ValueError(
            "LDR reading must be between 0 and 1023."
        )

    # Validate water distance before changing state.
    if distance_cm is not None:

        distance_cm = float(distance_cm)

        if not 0 <= distance_cm <= TANK_HEIGHT_CM:
            raise ValueError(
                "Ultrasonic distance is outside the tank measurement range."
            )

    # Update physical classroom C1.
    c1 = next(
        room for room in ROOMS
        if room["id"] == "C1"
    )

    c1["occupied"] = int(bool(motion))

    C1_LDR_RAW = ldr_raw

    # Do not pretend raw ADC values are calibrated lux.
    # Retain the existing lux value until calibration.

    c1["source"] = "hardware"
    C1_SOURCE = "hardware"

    # Refresh classroom hardware timer.
    last_c1_hardware_reading_time = time.monotonic()

    # Calculate recommendation only.
    apply_lighting_rule(c1)

    # Update physical tank only when a valid measurement arrives.
    if distance_cm is not None:

        old_level = tank_percent

        HARDWARE_WATER_DISTANCE = distance_cm

        depth_cm = TANK_HEIGHT_CM - HARDWARE_WATER_DISTANCE

        tank_percent = max(
            0,
            min(
                100,
                (depth_cm / TANK_HEIGHT_CM) * 100
            )
        )

        last_water_change = tank_percent - old_level

        WATER_SOURCE = "hardware"

        # Refresh water hardware timer only for valid distance.
        last_water_hardware_reading_time = time.monotonic()

    return {
        "room": c1,
        "tank": get_tank()
    }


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

    distance_cm = (
        HARDWARE_WATER_DISTANCE
        if WATER_SOURCE == "hardware"
        else TANK_HEIGHT_CM - depth_cm
    )

    litres = TANK_CAPACITY_L * tank_percent / 100

    return {
        "percent": round(tank_percent, 1),
        "litres": round(litres),
        "capacity_litres": TANK_CAPACITY_L,
        "depth_cm": round(depth_cm, 1),
        "distance_cm": (
            round(distance_cm, 1)
            if distance_cm is not None
            else None
        ),
        "height_cm": TANK_HEIGHT_CM,
        "mode": WATER_MODE,
        "source": WATER_SOURCE
    }


# ==========================================================
# MANUAL TANK LEVEL CONTROL
# ==========================================================

def set_tank(percent):

    global tank_percent
    global last_water_change
    global WATER_SOURCE

    if WATER_SOURCE == "hardware":
        raise ValueError(
            "Manual tank control is unavailable while hardware monitoring is active."
        )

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

            if room_id == "C1" and C1_SOURCE == "hardware":
                raise ValueError(
                    "C1 is controlled by physical hardware."
                )

            if "occupied" in updates:

                room["occupied"] = int(
                    bool(updates["occupied"])
                )

            if "lux" in updates:

                room["lux"] = max(
                    0,
                    min(1000, float(updates["lux"]))
                )

            # Refresh recommendation without switching lights.
            apply_lighting_rule(room)

            return room

    return None


# ==========================================================
# WATER LEVEL SIMULATION
# ==========================================================

def update_water():

    global tank_percent
    global last_water_change

    # Never overwrite physical water measurements.
    if WATER_SOURCE == "hardware":
        return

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

        # C1 is physically monitored.
        if room["id"] == "C1" and C1_SOURCE == "hardware":
            continue

        lux_change = random.uniform(-12, 12)

        room["lux"] = max(
            0,
            min(1000, room["lux"] + lux_change)
        )

        # Update recommendation only.
        apply_lighting_rule(room)


# ==========================================================
# SIMULATION TICK
# ==========================================================

def tick():

    # Check for disconnected hardware before simulation updates.
    check_hardware_timeout()

    update_water()

    update_rooms()

    return snapshot()


# ==========================================================
# COMPLETE CAMPUS SNAPSHOT
# ==========================================================

def snapshot():

    # Also check timeout when state is requested without a tick.
    check_hardware_timeout()

    update_all_lighting()

    return {
        "project": "AwaazTwin",

        "timestamp": datetime.now().astimezone().isoformat(
            timespec="seconds"
        ),

        "simulation": (
            C1_SOURCE != "hardware"
            and WATER_SOURCE != "hardware"
        ),

        "rooms": ROOMS,

        "tank": get_tank(),

        "alerts": get_water_alerts(),

        "hardware": {
            "enabled": HARDWARE_ENABLED,
            "classroom_source": C1_SOURCE,
            "water_source": WATER_SOURCE,
            "ldr_raw": C1_LDR_RAW,
            "timeout_seconds": HARDWARE_TIMEOUT_SECONDS
        },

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


