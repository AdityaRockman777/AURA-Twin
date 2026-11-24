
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
    version="2.0.0"
)


# ==========================================================
# DATABASE INITIALIZATION
# ==========================================================

@app.on_event("startup")
def startup():
    database.init_db()
    record_snapshot()


def record_snapshot():

    state = simulator.snapshot()

    for room in state["rooms"]:

        database.save_reading(
            room,
            state["tank"]["percent"],
            state["tank"]["litres"]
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

    record_snapshot()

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

    record_snapshot()

    return {
        "room": updated
    }


# ==========================================================
# WATER TANK CONTROL
# ==========================================================

@app.post("/api/tank")
def update_tank(controls: TankControls):

    tank = simulator.set_tank(controls.percent)

    record_snapshot()

    return {
        "tank": tank
    }


# ==========================================================
# ANALYTICS
# ==========================================================

@app.get("/api/analytics")
def analytics():

    state = simulator.snapshot()

    return {
        "energy": energy_summary(state["rooms"]),
        "readings": database.recent_readings(300)
    }


# ==========================================================
# MACHINE LEARNING INSIGHTS
# ==========================================================

@app.get("/api/ai")
def ai_insights():

    readings = database.recent_readings(500)

    current_percent = simulator.get_tank()["percent"]

    return ml_insights(
        readings,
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

