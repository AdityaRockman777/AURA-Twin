from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pathlib import Path

from . import database
from .schemas import RoomControls, TankControls
from . import simulator
from .rules_ml import room_alerts, tank_alert, energy_summary, anomaly_demo

BASE = Path(__file__).resolve().parent.parent
app = FastAPI(title="AwaazTwin API", version="1.0.0")

@app.on_event("startup")
def startup():
    database.init_db()
    record_snapshot()

def record_snapshot():
    state = simulator.snapshot()
    for room in state["rooms"]:
        database.save_reading(room, state["tank"]["percent"], state["tank"]["litres"])

def collect_alerts():
    state = simulator.snapshot()
    alerts = []
    for room in state["rooms"]:
        alerts.extend(room_alerts(room))
    water = tank_alert(state["tank"]["percent"])
    if water:
        alerts.append(water)
    return alerts

@app.get("/api/state")
def get_state():
    state = simulator.snapshot()
    alerts = collect_alerts()
    return {**state, "alerts": alerts, "energy": energy_summary(state["rooms"])}

@app.post("/api/tick")
def tick():
    state = simulator.tick()
    record_snapshot()
    alerts = collect_alerts()
    for a in alerts:
        database.add_event(a["severity"], a["source"], a["message"])
    return {**state, "alerts": alerts, "energy": energy_summary(state["rooms"])}

@app.post("/api/rooms/{room_id}")
def update_room(room_id: str, controls: RoomControls):
    updated = simulator.set_room(room_id, controls.model_dump(exclude_unset=True))
    if updated is None:
        raise HTTPException(status_code=404, detail="Room not found")
    record_snapshot()
    return {"room": updated, "alerts": room_alerts(updated)}

@app.post("/api/tank")
def update_tank(controls: TankControls):
    tank = simulator.set_tank(controls.percent)
    alert = tank_alert(tank["percent"])
    if alert:
        database.add_event(alert["severity"], alert["source"], alert["message"])
    record_snapshot()
    return {"tank": tank, "alert": alert}

@app.get("/api/events")
def events():
    return database.latest_events()

@app.get("/api/analytics")
def analytics():
    state = simulator.snapshot()
    return {
        "energy": energy_summary(state["rooms"]),
        "readings": database.recent_readings(30),
        "events": database.latest_events(20)
    }

@app.get("/api/ai")
def ai_insights():
    readings = database.recent_readings(30)
    return {
        "anomaly": anomaly_demo(readings),
        "tank_prediction": {
            "label": "Illustrative trend estimate",
            "message": "The prototype records tank-level history. A reliable forecast needs a longer set of real, time-stamped readings.",
            "current_percent": simulator.get_tank()["percent"],
            "disclaimer": "Exploratory demonstration; not a validated ML prediction."
        }
    }

@app.get("/")
def home():
    return FileResponse(BASE / "frontend" / "index.html")

app.mount("/static", StaticFiles(directory=BASE / "frontend"), name="static")
