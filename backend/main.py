
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from . import database
from .schemas import RoomControls, TankControls, HardwareReading
from . import simulator
from .rules_ml import (
    energy_summary,
    ml_insights,
    predict_tank_level
)
from .agent import water_alert_agent
from .telegram_service import send_telegram


BASE = Path(__file__).resolve().parent.parent

app = FastAPI(
    title="AURA-Twin API",
    version="2.6.0"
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

        if room["id"] == "C1" and room.get("source") == "hardware":
            continue

        database.save_reading(
            room,
            state["tank"]["percent"],
            state["tank"]["litres"],
            timestamp=state["timestamp"],
            source=room.get("source", "simulation")
        )

    # Save water history only when simulation is active.
    if record_water and state["tank"]["source"] == "simulation":

        database.save_water_reading(
            state["tank"],
            timestamp=state["timestamp"],
            source="simulation"
        )

    return state


# ==========================================================
# WATER TELEGRAM ALERT AGENT
# ==========================================================

def evaluate_water_telegram(state):

    tank = state.get("tank", {})

    current_percent = tank.get("percent")
    active_source = tank.get("source")

    if current_percent is None:
        return

    if active_source not in ("simulation", "hardware"):
        return

    # Get recent water readings.
    all_history = database.recent_water_readings(500)

    # Use only readings from the currently active source.
    water_history = [
        reading
        for reading in all_history
        if reading.get("source") == active_source
    ]

    # Generate the existing 60-second ML prediction.
    prediction = predict_tank_level(
        water_history,
        current_percent
    )

    predicted_percent = prediction.get("predicted_percent")

    # Diagnostic: display actual and predicted water levels.
    print(
        f"WATER ALERT DEBUG | "
        f"Source: {active_source} | "
        f"Actual: {current_percent}% | "
        f"Predicted: {predicted_percent}%"
    )

    # Ask the existing agent whether an alert is required.
    alerts = water_alert_agent.evaluate(
        current_percent,
        predicted_percent
    )

    # Send each newly triggered alert through Telegram.
    for alert in alerts:

        success = send_telegram(alert["message"])

        # Mark as sent only when Telegram accepts the request.
        water_alert_agent.mark_sent(
            alert["alert_id"],
            success
        )

        if success:

            severity = (
                "critical"
                if alert["source"] == "actual"
                else "warning"
            )

            database.add_event(
                severity=severity,
                source=f"telegram_agent:{active_source}",
                message=(
                    f"Telegram notification sent. "
                    f"{alert['message']}"
                )
            )

            print(
                f"Water alert Telegram sent: {alert['alert_id']}"
            )

        else:

            print(
                f"Water alert Telegram failed: {alert['alert_id']}"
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

    record_snapshot(
        record_water=True,
        state=state
    )

    # Evaluate only when simulation produced a new water reading.
    if state["tank"]["source"] == "simulation":
        evaluate_water_telegram(state)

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

    # Save physical C1 classroom reading.
    state = simulator.snapshot()

    database.save_reading(
        result["room"],
        state["tank"]["percent"],
        state["tank"]["litres"],
        timestamp=timestamp,
        source="hardware"
    )

    # Save and evaluate only valid physical water measurements.
    if reading.distance_cm is not None:

        database.save_water_reading(
            result["tank"],
            timestamp=timestamp,
            source="hardware"
        )

        evaluate_water_telegram(state)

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

    state = record_snapshot(record_water=True)

    # Manual simulation level changes can trigger alerts too.
    if tank["source"] == "simulation":
        evaluate_water_telegram(state)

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

