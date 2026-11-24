
import numpy as np

from sklearn.ensemble import (
    RandomForestClassifier,
    RandomForestRegressor
)


# ==========================================================
# CONFIGURATION
# ==========================================================

SENSOR_INTERVAL_SECONDS = 5
PREDICTION_HORIZON_SECONDS = 60

FUTURE_STEPS = (
    PREDICTION_HORIZON_SECONDS // SENSOR_INTERVAL_SECONDS
)

TARIFF = 8
OPERATING_HOURS = 8

ROOM_IDS = ["C1", "C2", "C3", "L1", "L2"]

TREND_WINDOW = 8
DISPARITY_THRESHOLD = 10.0

# CLASSROOM LIGHTING SETTINGS
LUX_THRESHOLD = 300.0

# WATER ALERT SETTINGS
SUDDEN_WATER_CHANGE_THRESHOLD = 1.5
SUDDEN_WATER_DROP_THRESHOLD = 15.0

LOW_WATER_CRITICAL = 20.0
LOW_WATER_WARNING = 25.0

HIGH_WATER_CRITICAL = 90.0
HIGH_WATER_WARNING = 85.0

# PREDICTIVE WATER ALERT SETTINGS
PREDICTED_LOW_WATER_WARNING = 25.0
PREDICTED_LOW_WATER_CRITICAL = 20.0

PREDICTED_HIGH_WATER_WARNING = 80.0
PREDICTED_HIGH_WATER_CRITICAL = 90.0


# ==========================================================
# 1. ENERGY ANALYTICS
# ==========================================================

def energy_summary(rooms, tariff=TARIFF, hours=OPERATING_HOURS):

    total_watts = sum(
        room["load_w"]
        for room in rooms
        if room["lights_on"]
    )

    energy_kwh = (total_watts * hours) / 1000
    cost = energy_kwh * tariff

    total_possible_watts = sum(
        room["load_w"]
        for room in rooms
    )

    possible_kwh = (
        total_possible_watts * hours
    ) / 1000

    possible_cost = possible_kwh * tariff

    savings_kwh = max(
        0,
        possible_kwh - energy_kwh
    )

    savings_cost = savings_kwh * tariff

    return {
        "active_load_w": round(total_watts, 2),
        "energy_kwh": round(energy_kwh, 2),
        "estimated_cost": round(cost, 2),
        "possible_energy_kwh": round(possible_kwh, 2),
        "potential_savings_kwh": round(savings_kwh, 2),
        "potential_savings_cost": round(savings_cost, 2),
        "tariff": tariff,
        "operating_hours": hours
    }


# ==========================================================
# 2. CLASSROOM ML: OCCUPANCY + LIGHTING
# ==========================================================

def get_classroom_features(pir, lux):

    pir = float(pir)
    lux = float(lux)

    return [
        pir,
        np.log1p(max(0, lux))
    ]


def generate_classroom_training_data(
    samples=12000,
    random_state=42
):

    rng = np.random.default_rng(random_state)

    X = []
    y = []

    for _ in range(samples):

        actual_occupied = int(
            rng.integers(0, 2)
        )

        if actual_occupied:

            pir = int(
                rng.random() < 0.92
            )

        else:

            pir = int(
                rng.random() < 0.04
            )

        lux = rng.uniform(10, 1200)

        features = get_classroom_features(
            pir,
            lux
        )

        X.append(features)
        y.append(actual_occupied)

    return np.array(X), np.array(y)


def train_classroom_model():

    X, y = generate_classroom_training_data()

    model = RandomForestClassifier(
        n_estimators=150,
        max_depth=10,
        min_samples_leaf=3,
        random_state=42,
        class_weight="balanced",
        n_jobs=-1
    )

    model.fit(X, y)

    return model


CLASSROOM_MODEL = train_classroom_model()


def predict_classroom_occupancy(readings):

    latest_by_room = {}

    for reading in readings:

        room_id = (
            reading.get("room_id")
            or reading.get("room")
        )

        if room_id:
            latest_by_room[room_id] = reading

    results = []

    for room_id in ROOM_IDS:

        reading = latest_by_room.get(room_id)

        if reading is None:

            results.append({
                "room": room_id,
                "room_id": room_id,
                "status": "waiting",
                "message": "Waiting for sensor readings."
            })

            continue

        try:

            pir = float(reading["occupied"])
            lux = float(reading["lux"])

            if pir not in (0, 1):
                raise ValueError("Invalid PIR reading")

            if not np.isfinite(lux) or lux < 0:
                raise ValueError("Invalid lux reading")

            features = np.array([[
                *get_classroom_features(
                    pir,
                    lux
                )
            ]])

            prediction = int(
                CLASSROOM_MODEL.predict(features)[0]
            )

            probabilities = (
                CLASSROOM_MODEL.predict_proba(features)[0]
            )

            confidence = float(
                np.max(probabilities) * 100
            )

            predicted_occupied = prediction == 1

            recommended_lights = (
                predicted_occupied
                and lux < LUX_THRESHOLD
            )

            if not predicted_occupied:

                reason = "Room predicted empty."

            elif lux < LUX_THRESHOLD:

                reason = "Room occupied and ambient light is low."

            else:

                reason = "Room occupied but ambient light is sufficient."

            results.append({

                "room": room_id,
                "room_id": room_id,

                "status": "ready",

                "pir_reading": int(pir),

                "lux": round(lux, 2),

                "predicted_occupied": predicted_occupied,

                "occupancy_label": (
                    "Occupied"
                    if predicted_occupied
                    else "Empty"
                ),

                "occupancy_confidence": round(
                    confidence, 2
                ),

                "recommended_lights_on": bool(
                    recommended_lights
                ),

                "lighting_recommendation": (
                    "ON"
                    if recommended_lights
                    else "OFF"
                ),

                "actual_lights_on": bool(
                    reading.get("lights_on", False)
                ),

                "reason": reason

            })

        except (KeyError, TypeError, ValueError):

            results.append({

                "room": room_id,
                "room_id": room_id,

                "status": "error",

                "message": "Invalid classroom sensor data."

            })

    occupied_count = sum(
        1
        for room in results
        if room.get("predicted_occupied") is True
    )

    return {

        "status": "ready",

        "occupied_count": occupied_count,

        "empty_count": len(ROOM_IDS) - occupied_count,

        "samples": results

    }


# ==========================================================
# 3. SYNTHETIC WATER TRAINING DATA
# ==========================================================

def generate_tank_training_data(
    trajectories=500,
    readings_per_trajectory=100
):

    rng = np.random.default_rng(42)

    X = []
    y = []

    for _ in range(trajectories):

        level = rng.uniform(30, 95)
        consumption_rate = rng.uniform(0.01, 0.20)

        history = [
            level,
            level,
            level
        ]

        for _ in range(readings_per_trajectory):

            change = -consumption_rate

            if rng.random() < 0.025:
                change += rng.uniform(1, 6)

            noise = rng.normal(0, 0.04)

            level = np.clip(
                level + change + noise,
                0,
                100
            )

            history.append(level)

        for index in range(
            2,
            len(history) - FUTURE_STEPS
        ):

            older = history[index - 2]
            previous = history[index - 1]
            current = history[index]

            feature_vector = [
                older,
                previous,
                current,
                current - previous,
                previous - older
            ]

            future_level = history[
                index + FUTURE_STEPS
            ]

            X.append(feature_vector)
            y.append(future_level)

    return np.array(X), np.array(y)


# ==========================================================
# 4. TRAIN RANDOM FOREST REGRESSOR
# ==========================================================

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


TANK_MODEL = train_random_forest()


# ==========================================================
# 5. CLEAN WATER HISTORY
# ==========================================================

def clean_water_history(water_history):

    cleaned = []

    for reading in water_history:

        try:

            value = float(
                reading["tank_percent"]
            )

            if np.isfinite(value):

                cleaned.append(
                    float(np.clip(value, 0, 100))
                )

        except (KeyError, TypeError, ValueError):
            continue

    return cleaned


# ==========================================================
# 6. LINEAR REGRESSION TREND FORECAST
# ==========================================================

def calculate_trend_prediction(history):

    recent_values = np.array(
        history[-TREND_WINDOW:],
        dtype=float
    )

    if len(recent_values) < 3:
        return None, None, None

    time_values = (
        np.arange(len(recent_values))
        * SENSOR_INTERVAL_SECONDS
    )

    slope, intercept = np.polyfit(
        time_values,
        recent_values,
        1
    )

    future_time = (
        time_values[-1]
        + PREDICTION_HORIZON_SECONDS
    )

    trend_prediction = (
        slope * future_time + intercept
    )

    trend_prediction = float(
        np.clip(trend_prediction, 0, 100)
    )

    change_per_interval = (
        slope * SENSOR_INTERVAL_SECONDS
    )

    change_per_minute = slope * 60

    return (
        trend_prediction,
        float(change_per_interval),
        float(change_per_minute)
    )


# ==========================================================
# 7. WATER LEVEL ALERTS
#
# ACTUAL SENSOR ALERTS:
#   Critical low: <=20%
#   Warning low: <=25%
#   Warning high: >=85%
#   Critical high: >=90%
#
# PREDICTIVE ML ALERTS:
#   Warning low: <=25%
#   Critical low: <=20%
#   Warning high: >=80%
#   Critical high: >=90%
# ==========================================================

def calculate_water_risk(
    current_percent,
    change_per_minute,
    history,
    predicted_percent=None
):

    current = float(current_percent)

    predicted = (
        float(predicted_percent)
        if predicted_percent is not None
        else None
    )

    sudden_change = 0.0

    if len(history) >= 2:
        sudden_change = history[-1] - history[-2]

    # ------------------------------------------------------
    # 1. ACTUAL SENSOR: CRITICAL LOW
    # ------------------------------------------------------

    if current <= LOW_WATER_CRITICAL:

        return {
            "status": "critical",
            "alert": True,
            "alert_type": "low_water",
            "alert_source": "actual",
            "message": "RED ALERT: Actual water level is at or below 20%."
        }

    # ------------------------------------------------------
    # 2. ACTUAL SENSOR: CRITICAL HIGH
    # ------------------------------------------------------

    if current >= HIGH_WATER_CRITICAL:

        return {
            "status": "critical",
            "alert": True,
            "alert_type": "overfill",
            "alert_source": "actual",
            "message": "RED ALERT: Actual water level is at or above 90%."
        }

    # ------------------------------------------------------
    # 3. PREDICTED LEVEL: CRITICAL LOW
    # ------------------------------------------------------

    if (
        predicted is not None
        and predicted <= PREDICTED_LOW_WATER_CRITICAL
    ):

        return {
            "status": "critical",
            "alert": True,
            "alert_type": "predicted_low_water",
            "alert_source": "predicted",
            "message": (
                f"RED ALERT: ML predicts water level may reach "
                f"{predicted:.1f}% within 1 minute."
            )
        }

    # ------------------------------------------------------
    # 4. PREDICTED LEVEL: CRITICAL HIGH
    # ------------------------------------------------------

    if (
        predicted is not None
        and predicted >= PREDICTED_HIGH_WATER_CRITICAL
    ):

        return {
            "status": "critical",
            "alert": True,
            "alert_type": "predicted_overfill",
            "alert_source": "predicted",
            "message": (
                f"RED ALERT: ML predicts water level may reach "
                f"{predicted:.1f}% within 1 minute."
            )
        }

    # ------------------------------------------------------
    # 5. SUDDEN WATER DROP
    # ------------------------------------------------------

    if sudden_change <= -SUDDEN_WATER_DROP_THRESHOLD:

        return {
            "status": "warning",
            "alert": True,
            "alert_type": "sudden_drop",
            "alert_source": "actual",
            "message": (
                "WARNING: Sudden large water-level drop of "
                f"{abs(sudden_change):.1f}% in one reading."
            )
        }

    # ------------------------------------------------------
    # 6. SUDDEN WATER RISE
    # ------------------------------------------------------

    if sudden_change >= SUDDEN_WATER_CHANGE_THRESHOLD:

        return {
            "status": "critical",
            "alert": True,
            "alert_type": "sudden_rise",
            "alert_source": "actual",
            "message": (
                "RED ALERT: Sudden large water-level increase detected!"
            )
        }

    # ------------------------------------------------------
    # 7. ACTUAL SENSOR: LOW WARNING
    # ------------------------------------------------------

    if current <= LOW_WATER_WARNING:

        return {
            "status": "warning",
            "alert": True,
            "alert_type": "low_water_warning",
            "alert_source": "actual",
            "message": "WARNING: Actual water level is approaching 20%."
        }

    # ------------------------------------------------------
    # 8. ACTUAL SENSOR: HIGH WARNING
    # ------------------------------------------------------

    if current >= HIGH_WATER_WARNING:

        return {
            "status": "warning",
            "alert": True,
            "alert_type": "high_water_warning",
            "alert_source": "actual",
            "message": "WARNING: Actual water level is approaching overfill."
        }

    # ------------------------------------------------------
    # 9. PREDICTED LEVEL: LOW WARNING
    # ------------------------------------------------------

    if (
        predicted is not None
        and predicted <= PREDICTED_LOW_WATER_WARNING
    ):

        return {
            "status": "warning",
            "alert": True,
            "alert_type": "predicted_low_water_warning",
            "alert_source": "predicted",
            "message": (
                f"WARNING: ML predicts water level may fall "
                f"to {predicted:.1f}% within 1 minute."
            )
        }

    # ------------------------------------------------------
    # 10. PREDICTED LEVEL: HIGH WARNING
    # ------------------------------------------------------

    if (
        predicted is not None
        and predicted >= PREDICTED_HIGH_WATER_WARNING
    ):

        return {
            "status": "warning",
            "alert": True,
            "alert_type": "predicted_high_water_warning",
            "alert_source": "predicted",
            "message": (
                f"WARNING: ML predicts water level may rise "
                f"to {predicted:.1f}% within 1 minute."
            )
        }

    # ------------------------------------------------------
    # 11. NORMAL
    # ------------------------------------------------------

    return {
        "status": "normal",
        "alert": False,
        "alert_type": None,
        "alert_source": None,
        "message": "Water level is within the normal range."
    }


# ==========================================================
# 8. WATER LEVEL PREDICTION
# ==========================================================

def predict_tank_level(
    water_history,
    current_percent
):

    history = clean_water_history(water_history)

    current = float(
        np.clip(current_percent, 0, 100)
    )

    if len(history) < 3:

        return {
            "status": "collecting_data",
            "current_percent": round(current, 2),
            "predicted_percent": None,
            "trend_prediction": None,
            "forecast_gap": None,
            "disparity_detected": False,
            "change_percent": None,
            "average_change_per_interval": None,
            "change_percent_per_minute": None,

            "water_risk": calculate_water_risk(
                current,
                0.0,
                history
            ),

            "horizon_seconds": PREDICTION_HORIZON_SECONDS,
            "horizon_label": "1 minute ahead",
            "message": "Collecting at least 3 water-level readings."
        }

    # Random Forest prediction.
    older = history[-3]
    previous = history[-2]
    latest = history[-1]

    features = np.array([[
        older,
        previous,
        latest,
        latest - previous,
        previous - older
    ]])

    rf_prediction = float(
        TANK_MODEL.predict(features)[0]
    )

    rf_prediction = float(
        np.clip(rf_prediction, 0, 100)
    )

    # Linear regression trend prediction.
    (
        trend_prediction,
        average_change,
        change_per_minute
    ) = calculate_trend_prediction(history)

    # Check latest actual water-level movement.
    latest_change = history[-1] - history[-2]

    # Falling water must not produce an increasing forecast.
    if average_change < 0 or latest_change < 0:

        trend_prediction = min(
            trend_prediction,
            current
        )

        predicted = min(
            rf_prediction,
            trend_prediction,
            current
        )

    # Rising water must not produce a decreasing forecast.
    elif average_change > 0 and latest_change > 0:

        trend_prediction = max(
            trend_prediction,
            current
        )

        predicted = max(
            rf_prediction,
            trend_prediction,
            current
        )

    else:

        predicted = current
        trend_prediction = current

    predicted = float(
        np.clip(predicted, 0, 100)
    )

    trend_prediction = float(
        np.clip(trend_prediction, 0, 100)
    )

    # Compare RF and trend forecasts.
    forecast_gap = abs(
        rf_prediction - trend_prediction
    )

    disparity_detected = (
        forecast_gap > DISPARITY_THRESHOLD
    )

    # Check BOTH actual and predicted water levels.
    water_risk = calculate_water_risk(
        current,
        change_per_minute,
        history,
        predicted
    )

    return {
        "status": "ready",

        "current_percent": round(current, 2),

        "predicted_percent": round(predicted, 2),

        "trend_prediction": round(
            trend_prediction, 2
        ),

        "forecast_gap": round(
            forecast_gap, 2
        ),

        "disparity_detected": disparity_detected,

        "change_percent": round(
            predicted - current, 2
        ),

        "average_change_per_interval": round(
            average_change, 4
        ),

        "change_percent_per_minute": round(
            change_per_minute, 4
        ),

        "water_risk": water_risk,

        "horizon_seconds": PREDICTION_HORIZON_SECONDS,

        "horizon_label": "1 minute ahead",

        "message": (
            "Water forecast uses Random Forest and recent "
            "linear trend. The final forecast follows the "
            "recent direction of water movement."
        )
    }


# ==========================================================
# 9. COMPLETE ML INSIGHTS
# ==========================================================

def ml_insights(
    room_readings,
    water_history,
    current_tank_percent
):

    classroom_result = predict_classroom_occupancy(
        room_readings
    )

    tank_prediction = predict_tank_level(
        water_history,
        current_tank_percent
    )

    history = clean_water_history(
        water_history
    )

    return {

        "classroom": classroom_result,

        "tank_prediction": tank_prediction,

        "tank_history": history[-60:],

        "training_status": {

            "classroom_model": "trained",

            "water_model": "trained",

            "prediction_horizon_seconds": PREDICTION_HORIZON_SECONDS,

            "sensor_interval_seconds": SENSOR_INTERVAL_SECONDS,

            "future_steps": FUTURE_STEPS,

            "training_data": "synthetic"

        }

    }
