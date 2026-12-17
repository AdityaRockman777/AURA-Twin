
import time
import math


# ==========================================================
# AURA-TWIN WATER ALERT AGENT
# ==========================================================

PREDICTED_HIGH_THRESHOLD = 80.0
PREDICTED_LOW_THRESHOLD = 30.0

ACTUAL_HIGH_THRESHOLD = 80.0
ACTUAL_LOW_THRESHOLD = 30.0

ALERT_COOLDOWN_SECONDS = 15 * 60
RETRY_INTERVAL_SECONDS = 60


class WaterAlertAgent:

    def __init__(self):
        self.active_alerts = set()
        self.last_alert_time = {}
        self.last_attempt_time = {}

    def _create_alert(
        self,
        alert_id,
        alert_type,
        source,
        level,
        message
    ):

        now = time.monotonic()

        if alert_id in self.active_alerts:
            return None

        last_sent = self.last_alert_time.get(alert_id, 0)

        if now - last_sent < ALERT_COOLDOWN_SECONDS:
            return None

        last_attempt = self.last_attempt_time.get(alert_id, 0)

        if now - last_attempt < RETRY_INTERVAL_SECONDS:
            return None

        self.last_attempt_time[alert_id] = now

        return {
            "alert_id": alert_id,
            "type": alert_type,
            "source": source,
            "level": round(float(level), 2),
            "message": message
        }

    def mark_sent(self, alert_id, success):

        if success:
            self.active_alerts.add(alert_id)
            self.last_alert_time[alert_id] = time.monotonic()

    def evaluate(self, current_percent, predicted_percent):

        alerts = []

        try:
            current = float(current_percent)

            if not math.isfinite(current) or not 0 <= current <= 100:
                current = None

        except (TypeError, ValueError):
            current = None

        try:
            predicted = (
                float(predicted_percent)
                if predicted_percent is not None
                else None
            )

            if predicted is not None and (
                not math.isfinite(predicted)
                or not 0 <= predicted <= 100
            ):
                predicted = None

        except (TypeError, ValueError):
            predicted = None

        # 1. PREDICTIVE OVERFILL

        if predicted is not None and predicted > PREDICTED_HIGH_THRESHOLD:

            alert = self._create_alert(
                "predicted_overfill",
                "overfill",
                "prediction",
                predicted,
                (
                    f"📈 AURA-Twin Predictive Alert\n\n"
                    f"Possible overfill detected.\n"
                    f"Forecasted water level: {predicted:.1f}%."
                )
            )

            if alert:
                alerts.append(alert)

        else:
            self.active_alerts.discard("predicted_overfill")

        # 2. PREDICTIVE LOW WATER

        if predicted is not None and predicted < PREDICTED_LOW_THRESHOLD:

            alert = self._create_alert(
                "predicted_low_water",
                "low_water",
                "prediction",
                predicted,
                (
                    f"📈 AURA-Twin Predictive Alert\n\n"
                    f"Possible critical low-water condition.\n"
                    f"Forecasted water level: {predicted:.1f}%."
                )
            )

            if alert:
                alerts.append(alert)

        else:
            self.active_alerts.discard("predicted_low_water")

        # 3. ACTUAL OVERFILL

        if current is not None and current > ACTUAL_HIGH_THRESHOLD:

            alert = self._create_alert(
                "actual_overfill",
                "overfill",
                "actual",
                current,
                (
                    f"🚑 AURA-Twin EMERGENCY\n\n"
                    f"Actual water level has crossed 80%.\n"
                    f"Current level: {current:.1f}%."
                )
            )

            if alert:
                alerts.append(alert)

        else:
            self.active_alerts.discard("actual_overfill")

        # 4. ACTUAL LOW WATER

        if current is not None and current < ACTUAL_LOW_THRESHOLD:

            alert = self._create_alert(
                "actual_low_water",
                "low_water",
                "actual",
                current,
                (
                    f"🚑 AURA-Twin EMERGENCY\n\n"
                    f"Actual water level has fallen below 30%.\n"
                    f"Current level: {current:.1f}%."
                )
            )

            if alert:
                alerts.append(alert)

        else:
            self.active_alerts.discard("actual_low_water")

        return alerts


water_alert_agent = WaterAlertAgent()


