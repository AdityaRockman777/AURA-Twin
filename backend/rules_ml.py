import numpy as np

def room_alerts(room):
    alerts = []
    if not room["occupied"] and room["lights_on"]:
        alerts.append({
            "severity": "warning",
            "source": room["name"],
            "message": "Possible lighting wastage: room is unoccupied while lights are ON."
        })
    if room["occupied"] and room["lux"] < 300:
        alerts.append({
            "severity": "info",
            "source": room["name"],
            "message": "Occupied room has low ambient light (<300 lux)."
        })
    return alerts

def tank_alert(percent):
    if percent < 30:
        return {"severity": "critical", "source": "Water tank", "message": "Low water level: below 30%."}
    if percent > 90:
        return {"severity": "warning", "source": "Water tank", "message": "High water level: above 90%."}
    return None

def energy_summary(rooms, tariff=8, hours=8):
    # Estimated daily energy if each room's configured lights are ON for the full operating period.
    # Wastage estimate assumes an empty room's lights remain ON for the configured period.
    total_kwh = 0.0
    wasted_kwh = 0.0
    for r in rooms:
        kwh = r["load_w"] * hours / 1000
        total_kwh += kwh
        if not r["occupied"] and r["lights_on"]:
            wasted_kwh += kwh
    return {
        "estimated_daily_kwh": round(total_kwh, 2),
        "estimated_daily_cost": round(total_kwh * tariff, 2),
        "potential_waste_kwh": round(wasted_kwh, 2),
        "potential_waste_cost": round(wasted_kwh * tariff, 2),
        "tariff": tariff,
        "operating_hours": hours
    }

def anomaly_demo(readings):
    # Transparent, illustrative rule-based flag: very large lux jump between stored samples.
    # No claim of a trained/validated ML model.
    if len(readings) < 2:
        return {"status": "collecting", "message": "Collecting simulated readings before checking unusual changes."}
    values = [float(r["lux"]) for r in readings if r.get("lux") is not None]
    if len(values) >= 2 and abs(values[0] - values[1]) > 500:
        return {"status": "flagged", "message": "Unusual light-intensity change detected in recent simulated readings."}
    return {"status": "normal", "message": "No large light-intensity jump detected in the latest samples."}
