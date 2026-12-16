

from datetime import datetime

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pathlib import Path

from . import database
from .schemas import RoomControls, TankControls, HardwareReading
from . import simulator
from .rules_ml import energy_summary, ml_insights


BASE = Path(__file__).resolve().parent.parent

app = FastAPI(
    title="AURA-Twin API",
    version="2.4.0"
)


# ==========================================================
# DATABASE INITIALIZATION
# ==========================================================

@app.on_event("startup")
def startup():

    database.init_db()

    record_snapshot()


def record_snapshot(record_water=True, state=None):

    if state is None:
        state = simulator.snapshot()

    # Save classroom readings with their actual source.
    for room in state["rooms"]:

        # Hardware C1 readings are saved by the hardware endpoint.
        # Avoid saving duplicate C1 readings during simulation ticks.
        if room["id"] == "C1" and room.get("source") == "hardware":
            continue

        database.save_reading(
            room,
            state["tank"]["percent"],
            state["tank"]["litres"],
            timestamp=state["timestamp"],
            source=room.get("source", "simulation")
        )

    # Save simulated water history only when simulation is active.
    if record_water and state["tank"]["source"] == "simulation":

        database.save_water_reading(
            state["tank"],
            timestamp=state["timestamp"],
            source="simulation"
        )

    return state


# ==========================================================
# CAMPUS STATE
# ==========================================================

@app.get("/api/state")
def get_state():

    state = simulator.snapshot()

    return {
        **state,
        "energy": energy_summary(state["rooms"])
    }


# ==========================================================
# SIMULATION UPDATE
# ==========================================================

@app.post("/api/tick")
def tick():

    state = simulator.tick()

    record_snapshot(
        record_water=True,
        state=state
    )

    return {
        **state,
        "energy": energy_summary(state["rooms"])
    }


# ==========================================================
# ARDUINO HARDWARE READING
# ==========================================================

@app.post("/api/hardware-reading")
def hardware_reading(reading: HardwareReading):

    timestamp = datetime.now().astimezone().isoformat(
        timespec="seconds"
    )

    try:

        result = simulator.update_hardware_reading(
            motion=reading.motion,
            ldr_raw=reading.ldr_raw,
            distance_cm=reading.distance_cm
        )

    except (ValueError, TypeError) as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    # Save the physical C1 classroom reading.
    state = simulator.snapshot()

    database.save_reading(
        result["room"],
        state["tank"]["percent"],
        state["tank"]["litres"],
        timestamp=timestamp,
        source="hardware"
    )

    # Save water history only for valid physical measurements.
    if reading.distance_cm is not None:

        database.save_water_reading(
            result["tank"],
            timestamp=timestamp,
            source="hardware"
        )

    return {
        "status": "success",
        "message": "Hardware reading received",
        "room": result["room"],
        "tank": result["tank"]
    }


# ==========================================================
# CLASSROOM CONTROL
# ==========================================================

@app.post("/api/rooms/{room_id}")
def update_room(room_id: str, controls: RoomControls):

    try:

        updated = simulator.set_room(
            room_id,
            controls.model_dump(exclude_unset=True)
        )

    except ValueError as error:

        raise HTTPException(
            status_code=409,
            detail=str(error)
        )

    if updated is None:

        raise HTTPException(
            status_code=404,
            detail="Room not found"
        )

    record_snapshot(record_water=False)

    return {
        "room": updated
    }


# ==========================================================
# WATER TANK CONTROL
# ==========================================================

@app.post("/api/tank")
def update_tank(controls: TankControls):

    try:

        tank = simulator.set_tank(controls.percent)

    except ValueError as error:

        raise HTTPException(
            status_code=409,
            detail=str(error)
        )

    record_snapshot(record_water=True)

    return {
        "tank": tank
    }


# ==========================================================
# WATER SIMULATION MODE
# ==========================================================

@app.post("/api/water-mode")
def update_water_mode(payload: dict):

    mode = payload.get("mode")

    try:

        tank = simulator.set_water_mode(mode)

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    record_snapshot(record_water=True)

    return {
        "tank": tank,
        "message": "Water simulation mode changed to " + mode
    }


# ==========================================================
# ANALYTICS
# ==========================================================

@app.get("/api/analytics")
def analytics():

    state = simulator.snapshot()

    return {
        "energy": energy_summary(state["rooms"]),
        "readings": database.recent_readings(300),
        "water_history": database.recent_water_readings(500),
        "water_reading_count": database.water_reading_count(),
        "events": database.latest_events(20)
    }


# ==========================================================
# MACHINE LEARNING INSIGHTS
# ==========================================================

@app.get("/api/ai")
def ai_insights():

    room_readings = database.recent_readings(500)

    water_readings = database.recent_water_readings(500)

    current_percent = simulator.get_tank()["percent"]

    return ml_insights(
        room_readings,
        water_readings,
        current_percent
    )


# ==========================================================
# FRONTEND
# ==========================================================

@app.get("/")
def home():

    return FileResponse(
        BASE / "frontend" / "index.html"
    )


app.mount(
    "/static",
    StaticFiles(directory=BASE / "frontend"),
    name="static"
)
