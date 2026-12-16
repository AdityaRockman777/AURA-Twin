
import argparse
import json
import random
import time
import urllib.request
import urllib.error

import serial


API_URL = "https://aura-twin.onrender.com/api/hardware-reading"

BAUD_RATE = 9600
POST_INTERVAL_SECONDS = 5


# ==========================================================
# SEND REAL HARDWARE DATA TO BACKEND
# ==========================================================

def send_to_backend(reading):

    payload = json.dumps(reading).encode("utf-8")

    request = urllib.request.Request(
        API_URL,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    with urllib.request.urlopen(request, timeout=15) as response:

        return (
            response.status,
            response.read().decode("utf-8")
        )


# ==========================================================
# PARSE ARDUINO SENSOR DATA
# ==========================================================

def parse_sensor_line(line):

    parts = line.strip().split(",")

    if len(parts) != 4 or parts[0] != "SENSOR":
        return None

    try:

        distance_cm = (
            None if parts[1] == "INVALID"
            else float(parts[1])
        )

        ldr_raw = int(parts[2])
        motion = int(parts[3])

        if not 0 <= ldr_raw <= 1023:
            return None

        if motion not in (0, 1):
            return None

        if (
            distance_cm is not None
            and not 0 <= distance_cm <= 400
        ):
            return None

        return {
            "distance_cm": distance_cm,
            "ldr_raw": ldr_raw,
            "motion": bool(motion)
        }

    except ValueError:
        return None


# ==========================================================
# SOFTWARE SENSOR SIMULATION
# ==========================================================

def generate_simulated_reading(previous):

    distance = previous["distance_cm"]
    ldr = previous["ldr_raw"]
    motion = previous["motion"]

    # Simulate small tank-level changes.
    distance += random.uniform(-2.0, 2.0)
    distance = max(20.0, min(180.0, distance))

    # Simulate changing light intensity.
    ldr += random.randint(-40, 40)
    ldr = max(0, min(1023, ldr))

    # Occasionally change occupancy.
    if random.random() < 0.25:
        motion = not motion

    return {
        "distance_cm": round(distance, 2),
        "ldr_raw": ldr,
        "motion": motion
    }


# ==========================================================
# LOCAL SIMULATION MODE
# ==========================================================

def run_simulation():

    print("AURA-Twin local sensor simulation started.")
    print("No Arduino connection required.")
    print("No readings will be sent to the hardware endpoint.")
    print("Press Ctrl+C to stop.\n")

    reading = {
        "distance_cm": 100.0,
        "ldr_raw": 500,
        "motion": False
    }

    try:

        while True:

            reading = generate_simulated_reading(reading)

            # Create the same serial format produced by Arduino.
            motion_value = int(reading["motion"])

            simulated_line = (
                f"SENSOR,"
                f"{reading['distance_cm']},"
                f"{reading['ldr_raw']},"
                f"{motion_value}"
            )

            # Test the actual Arduino parsing function.
            parsed_reading = parse_sensor_line(simulated_line)

            print(
                f"Simulated serial: {simulated_line}"
            )

            print(
                f"Parsed reading: {parsed_reading}\n"
            )

            time.sleep(POST_INTERVAL_SECONDS)

    except KeyboardInterrupt:

        print("\nLocal simulation stopped.")


# ==========================================================
# REAL ARDUINO MODE
# ==========================================================

def run_hardware(port):

    arduino = None

    try:

        print(f"Connecting to Arduino on {port}...")

        arduino = serial.Serial(
            port,
            BAUD_RATE,
            timeout=1
        )

        time.sleep(2)

        print("Arduino connected.")
        print("Sending real readings to AURA-Twin.")
        print("Press Ctrl+C to stop.\n")

        latest_reading = None
        last_post = time.monotonic()

        while True:

            line = arduino.readline().decode(
                "utf-8",
                errors="ignore"
            ).strip()

            if line:

                reading = parse_sensor_line(line)

                if reading is not None:
                    latest_reading = reading

            now = time.monotonic()

            if (
                latest_reading is not None
                and now - last_post >= POST_INTERVAL_SECONDS
            ):

                try:

                    status, response = send_to_backend(
                        latest_reading
                    )

                    print(
                        f"Sent: {latest_reading} | "
                        f"HTTP {status} | {response}"
                    )

                except urllib.error.HTTPError as error:

                    print(f"Backend error: HTTP {error.code}")

                    print(
                        error.read().decode(
                            "utf-8",
                            errors="ignore"
                        )
                    )

                except Exception as error:

                    print(f"Could not send reading: {error}")

                last_post = now

    except serial.SerialException as error:

        print(f"Arduino connection error: {error}")

    except KeyboardInterrupt:

        print("\nBridge stopped.")

    finally:

        if arduino is not None and arduino.is_open:
            arduino.close()


# ==========================================================
# MAIN
# ==========================================================

def main():

    parser = argparse.ArgumentParser(
        description="AURA-Twin sensor bridge"
    )

    parser.add_argument(
        "port",
        nargs="?",
        help="Arduino COM port, e.g. COM5"
    )

    parser.add_argument(
        "--simulate",
        action="store_true",
        help="Run local sensor simulation without Arduino"
    )

    args = parser.parse_args()

    if args.simulate:

        if args.port:
            parser.error(
                "Do not provide a COM port with --simulate."
            )

        run_simulation()

    else:

        if not args.port:
            parser.error(
                "Provide an Arduino COM port or use --simulate."
            )

        run_hardware(args.port)


if __name__ == "__main__":
    main()



