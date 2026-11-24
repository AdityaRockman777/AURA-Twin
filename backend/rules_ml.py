
import numpy as np
from sklearn.ensemble import IsolationForest, RandomForestRegressor


# ==========================================================
# 1. ENERGY ANALYTICS
# ==========================================================

def energy_summary(rooms, tariff=8, hours=8):

    total_kwh = 0.0
    wasted_kwh = 0.0

    for room in rooms:

        kwh = float(room["load_w"]) * hours / 1000
        total_kwh += kwh

        if not room["occupied"] and room["lights_on"]:
            wasted_kwh += kwh

    return {
        "estimated_daily_kwh": round(total_kwh, 2),
        "estimated_daily_cost": round(total_kwh * tariff, 2),
        "potential_waste_kwh": round(wasted_kwh, 2),
        "potential_waste_cost": round(wasted_kwh * tariff, 2),
        "tariff": tariff,
        "operating_hours": hours
    }


# ==========================================================
# 2. ISOLATION FOREST - ANOMALY DETECTION
# ==========================================================

def train_isolation_forest():

    rng = np.random.default_rng(42)

    count = 3000

    occupied = rng.integers(0, 2, count)

    light_probability = np.where(
        occupied == 1, 0.80, 0.12
    )

    lights_on = (
        rng.random(count) < light_probability
    ).astype(int)

    lux = np.clip(
        rng.normal(450, 160, count),
        50,
        950
    )

    tank_percent = rng.uniform(20, 95, count)

    training_data = np.column_stack([
        occupied,
        lux / 1000,
        lights_on,
        tank_percent / 100
    ])

    model = IsolationForest(
        n_estimators=150,
        contamination=0.04,
        random_state=42
    )

    model.fit(training_data)

    return model


# Train Isolation Forest
isolation_model = train_isolation_forest()


def detect_anomalies(readings):

    if not readings:

        return {
            "status": "collecting",
            "message": "Waiting for sensor readings.",
            "source": None,
            "samples": [],
            "anomalies": [],
            "normal_count": 0,
            "anomaly_count": 0,
            "model": "Isolation Forest"
        }

    latest_by_room = {}

    for reading in readings:

        room_id = reading.get("room_id")

        if room_id and room_id not in latest_by_room:
            latest_by_room[room_id] = reading

    samples = []
    anomalies = []

    for room_id, reading in latest_by_room.items():

        try:

            features = np.array([[
                float(reading["occupied"]),
                float(reading["lux"]) / 1000,
                float(reading["lights_on"]),
                float(reading["tank_percent"]) / 100
            ]])

            prediction = int(
                isolation_model.predict(features)[0]
            )

            score = float(
                isolation_model.decision_function(features)[0]
            )

            is_anomaly = prediction == -1

            sample = {
                "room_id": str(room_id),
                "lux": round(float(reading["lux"]), 1),
                "occupied": int(reading["occupied"]),
                "lights_on": int(reading["lights_on"]),
                "tank_percent": round(
                    float(reading["tank_percent"]), 1
                ),
                "score": round(score, 4),
                "classification": (
                    "anomaly" if is_anomaly else "normal"
                )
            }

            samples.append(sample)

            if is_anomaly:
                anomalies.append(sample)

        except (KeyError, TypeError, ValueError):
            continue

    anomaly_count = len(anomalies)
    normal_count = len(samples) - anomaly_count

    if anomaly_count > 0:

        source = ", ".join(
            item["room_id"] for item in anomalies
        )

        status = "flagged"

        message = (
            "Isolation Forest identified unusual sensor "
            "patterns in " + source + "."
        )

    else:

        source = None
        status = "normal"

        message = (
            "No unusual patterns were identified "
            "in the latest room readings."
        )

    return {
        "status": status,
        "message": message,
        "source": source,
        "samples": samples,
        "anomalies": anomalies,
        "normal_count": normal_count,
        "anomaly_count": anomaly_count,
        "model": "Isolation Forest"
    }


# ==========================================================
# 3. RANDOM FOREST - WATER LEVEL PREDICTION
# ==========================================================

def generate_tank_training_data():

    rng = np.random.default_rng(123)

    X = []
    y = []

    for _ in range(200):

        level = rng.uniform(20, 95)

        history = [level, level, level]

        for _ in range(60):

            consumption = rng.uniform(0.02, 0.30)

            refill = 0.0

            if rng.random() < 0.04:
                refill = rng.uniform(1.0, 8.0)

            noise = rng.normal(0, 0.025)

            next_level = np.clip(
                history[-1] - consumption + refill + noise,
                0,
                100
            )

            current = history[-1]
            previous = history[-2]
            older = history[-3]

            X.append([
                current,
                previous,
                older,
                current - previous,
                previous - older
            ])

            y.append(next_level)

            history.append(next_level)

    return np.array(X), np.array(y)


def train_random_forest():

    X, y = generate_tank_training_data()

    model = RandomForestRegressor(
        n_estimators=150,
        max_depth=12,
        min_samples_leaf=2,
        random_state=42,
        n_jobs=-1
    )

    model.fit(X, y)

    return model


# Train Random Forest
tank_model = train_random_forest()


# ==========================================================
# 4. HISTORICAL TANK DATA
# ==========================================================

def get_tank_history(readings, max_points=30):

    chronological = list(reversed(readings))

    levels = []

    for reading in chronological:

        try:

            value = float(reading["tank_percent"])

            if not np.isfinite(value):
                continue

            if not levels or abs(
                value - levels[-1]["percent"]
            ) > 0.0001:

                levels.append({
                    "percent": round(value, 2),
                    "timestamp": str(
                        reading.get("timestamp", "")
                    )
                })

        except (KeyError, TypeError, ValueError):
            continue

    return levels[-max_points:]


# ==========================================================
# 5. RANDOM FOREST PREDICTION
# ==========================================================

def predict_tank_level(readings, current_percent):

    chronological = list(reversed(readings))

    levels = []

    for reading in chronological:

        try:

            value = float(reading["tank_percent"])

            if not np.isfinite(value):
                continue

            if not levels or abs(value - levels[-1]) > 0.0001:
                levels.append(value)

        except (KeyError, TypeError, ValueError):
            continue

    if len(levels) < 3:

        return {
            "status": "collecting",
            "label": "Random Forest Regression",
            "message": (
                "Collecting at least three different "
                "tank-level readings."
            ),
            "current_percent": round(
                float(current_percent), 1
            ),
            "predicted_percent": None,
            "predicted_change": None,
            "trend": "waiting",
            "disclaimer": (
                "Exploratory model trained on synthetic "
                "water-level trajectories."
            ),
            "model": "Random Forest Regressor"
        }

    current = levels[-1]
    previous = levels[-2]
    older = levels[-3]

    features = np.array([[
        current,
        previous,
        older,
        current - previous,
        previous - older
    ]])

    predicted = float(
        tank_model.predict(features)[0]
    )

    predicted = float(
        np.clip(predicted, 0, 100)
    )

    change = predicted - current

    if change > 0.2:
        trend = "increasing"

    elif change < -0.2:
        trend = "decreasing"

    else:
        trend = "approximately stable"

    return {
        "status": "predicted",
        "label": "Random Forest Regression",
        "message": (
            "The model estimates that the next tank "
            "reading will be " + trend + "."
        ),
        "current_percent": round(
            float(current_percent), 1
        ),
        "predicted_percent": round(predicted, 2),
        "predicted_change": round(change, 2),
        "trend": trend,
        "disclaimer": (
            "Exploratory prediction trained on synthetic "
            "water-level trajectories. Not validated "
            "against real campus sensor data."
        ),
        "model": "Random Forest Regressor"
    }


# ==========================================================
# 6. COMBINED ML OUTPUT
# ==========================================================

def ml_insights(readings, current_percent):

    # Convert SQLite Row objects into dictionaries.
    readings = [
        dict(reading) for reading in readings
    ]

    anomaly_result = detect_anomalies(readings)

    prediction_result = predict_tank_level(
        readings,
        current_percent
    )

    tank_history = get_tank_history(readings)

    return {
        "anomaly": anomaly_result,
        "tank_prediction": prediction_result,
        "tank_history": tank_history
    }
