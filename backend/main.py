

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pathlib import Path

from . import database
from .schemas import RoomControls, TankControls
from . import simulator
from .rules_ml import energy_summary, ml_insights

BASE = Path(__file__).resolve().parent.parent

app = FastAPI(
    title="AURA-Twin API",
    version="2.2.0"
)


# ==========================================================
# DATABASE INITIALIZATION
# ==========================================================

@app.on_event("startup")
def startup():
    database.init_db()
    record_snapshot()


def record_snapshot(record_water=True):
    state = simulator.snapshot()

    # Save classroom readings.
    for room in state["rooms"]:
        database.save_reading(
            room,
            state["tank"]["percent"],
            state["tank"]["litres"],
            timestamp=state["timestamp"]
        )

    # Save one dedicated water reading when required.
    if record_water:
        database.save_water_reading(
            state["tank"],
            timestamp=state["timestamp"],
            source="simulation"
        )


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

    record_snapshot(record_water=True)

    return {
        **state,
        "energy": energy_summary(state["rooms"])
    }


# ==========================================================
# CLASSROOM CONTROL
# ==========================================================

@app.post("/api/rooms/{room_id}")
def update_room(room_id: str, controls: RoomControls):

    updated = simulator.set_room(
        room_id,
        controls.model_dump(exclude_unset=True)
    )

    if updated is None:
        raise HTTPException(
            status_code=404,
            detail="Room not found"
        )

    # Save classroom changes without duplicating water readings.
    record_snapshot(record_water=False)

    return {
        "room": updated
    }


# ==========================================================
# WATER TANK CONTROL
# ==========================================================

@app.post("/api/tank")
def update_tank(controls: TankControls):

    tank = simulator.set_tank(controls.percent)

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
