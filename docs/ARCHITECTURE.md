# AURA-Twin — System Architecture

> **Document status:** Source-verified architecture overview
> **Repository:** `AdityaRockman777/AURA-Twin`
> **Scope:** Describes the implementation present in the inspected source snapshot. It does not claim that physical hardware is currently connected or that the ML models have been validated with campus measurements.

## 1. Project overview

AURA-Twin (also named **AwaazTwin** in parts of the README and simulator response) is a campus energy and water digital-twin prototype. The configured campus contains five monitored spaces—three classrooms (`C1`–`C3`) and two laboratories (`L1`–`L2`)—plus one water tank.

The application combines:

- a browser-based monitoring dashboard;
- a FastAPI backend;
- an in-process campus and water simulator;
- a SQLite database for readings and events;
- exploratory machine-learning models for occupancy classification and water-level forecasting; and
- an optional Arduino-to-Python hardware ingestion path.

The implementation is **simulation-first but hardware-capable**. The simulator provides data when hardware is not supplying a measurement. The source code includes a hardware-reading API and a serial bridge; this means a hardware path is implemented, but it does not prove that hardware is connected in a particular deployment.

## 2. High-level architecture

```mermaid
flowchart TB
    subgraph UI[Browser dashboard]
        HTML[HTML] --> JS[Vanilla JavaScript]
        CSS[CSS styling]
        JS -->|HTTP JSON requests| API
        CHART[Chart.js visualizations] --> JS
    end

    subgraph HW[Optional hardware path]
        SENSORS[Ultrasonic sensor, LDR, PIR] --> ARDUINO[Arduino firmware]
        ARDUINO -->|USB serial: SENSOR,DISTANCE,LDR,MOTION| BRIDGE[Python serial bridge]
        BRIDGE -->|POST /api/hardware-reading| API
    end

    subgraph SERVER[FastAPI application]
        API[FastAPI routes] --> SIM[Campus simulator]
        API --> DB[(SQLite database)]
        API --> ML[Energy calculations and ML insights]
        SIM --> DB
        DB --> ML
        API --> STATIC[Serve frontend and /static assets]
    end
```

### Main data paths

1. **Dashboard and simulation:** The browser requests `/api/state`, then sends a `POST` to `/api/tick` on its five-second refresh cycle. The backend advances the simulator, records a snapshot and returns the current campus state and energy estimate.
2. **Optional hardware input:** Arduino sends a serial line to the Python bridge. The bridge parses the line and posts a JSON reading to `/api/hardware-reading`. The backend updates the hardware-backed classroom/tank state and stores the relevant reading.
3. **Analytics and ML:** The dashboard requests `/api/analytics` and `/api/ai`. The backend reads recent history from SQLite and passes it to the analytics and ML functions.

## 3. Frontend

The frontend is a static, single-page dashboard built with **HTML, CSS and vanilla JavaScript**; the inspected source does not use a frontend framework.

| File | Responsibility |
|---|---|
| `frontend/index.html` | Dashboard structure and the Overview, Classroom monitoring, Water tank and ML intelligence sections. |
| `frontend/style.css` | Dark dashboard styling, layout, responsive rules and status components. |
| `frontend/app.js` | API requests, navigation, rendering, controls, alerts, periodic refresh and chart updates. |

The dashboard uses Chart.js from a CDN for the water prediction chart. The stylesheet imports DM Mono, DM Sans and Manrope from Google Fonts.

The JavaScript API helper uses `fetch()` and JSON requests. On startup it loads the current state; then it calls `/api/tick` every five seconds. It also requests ML results and energy analytics, and sends control updates for rooms, the tank and water simulation mode.

## 4. Backend

The backend is a Python application using **FastAPI** and **Uvicorn**. The application object is titled `AURA-Twin API` and declares version `2.4.0`.

| File | Responsibility |
|---|---|
| `backend/main.py` | Creates the FastAPI app, initializes persistence, defines API routes and serves the frontend. |
| `backend/schemas.py` | Defines Pydantic request models for room controls, tank controls and hardware readings. |
| `backend/simulator.py` | Holds campus/tank state, simulation updates, automatic lighting rules, hardware-source state and timeout fallback. |
| `backend/database.py` | Creates and queries SQLite tables and stores classroom, water and event records. |
| `backend/rules_ml.py` | Calculates energy estimates, trains the in-memory Random Forest models and produces ML insights and water-risk results. |

### HTTP routes observed in `backend/main.py`

| Method | Route | Purpose |
|---|---|---|
| `GET` | `/` | Serves `frontend/index.html`. |
| `GET` | `/api/state` | Returns the current simulator snapshot and an energy summary. |
| `POST` | `/api/tick` | Advances simulation, records a snapshot and returns updated state and energy summary. |
| `POST` | `/api/hardware-reading` | Accepts a validated hardware reading and updates the hardware-backed state. |
| `POST` | `/api/rooms/{room_id}` | Applies room occupancy/light-level controls where simulation controls are permitted. |
| `POST` | `/api/tank` | Applies a manual simulated tank level where hardware is not controlling the tank. |
| `POST` | `/api/water-mode` | Changes the water simulator mode. |
| `GET` | `/api/analytics` | Returns energy estimates, recent readings, water history, reading count and latest events. |
| `GET` | `/api/ai` | Runs classroom and water ML analysis using recent database history. |

The frontend asset directory is mounted at `/static`.

## 5. Campus simulation and control rules

The simulator configures five spaces:

- Classrooms: `C1`, `C2`, `C3` (illustrative lighting load: 400 W each).
- Laboratories: `L1`, `L2` (illustrative lighting load: 600 W each).

The current configuration uses a 5,000 L tank with a nominal height of 200 cm, an electricity tariff of ₹8/kWh, eight operating hours and a 300-lux lighting threshold. These are configured demonstration assumptions, not measured campus values.

### Automatic lighting rule

The simulator applies the following rule to each room:

- If the room is unoccupied, lights are turned off.
- If the room is occupied and ambient light is below 300 lux, lights are turned on.
- Otherwise, lights are turned off.

The room-control API recalculates this rule after applying room occupancy/lux changes. The final lighting state is therefore rule-controlled rather than an independent manual light toggle.

### Water simulation

The simulator supports these water modes: `normal`, `heavy`, `refill`, `sudden_drop` and `paused`. The selected mode changes the simulated tank level during simulator ticks. Physical water readings are not overwritten by the simulation while the water source is marked as hardware.

Classroom and water hardware sources have independent 15-second timeout checks. When a hardware source times out, the corresponding source returns to simulation mode.

## 6. Database

The application uses Python's built-in `sqlite3` module. The database file is created at the repository root as `awaaztwin.db`; tables are initialized when the FastAPI application starts.

| Table | Stored information |
|---|---|
| `readings` | Timestamp, room ID, occupancy, lux, lights state, associated tank values and reading source. |
| `water_readings` | Timestamp, tank percentage/litres, distance, depth and reading source. |
| `events` | Timestamp, severity, source and event message. |

Indexes are created for room/timestamp and water/timestamp lookups. Reading records include a `source` value to distinguish `simulation` from `hardware` data.

The analytics route returns up to 300 recent classroom readings, up to 500 water readings and the latest 20 event records. The ML route uses up to 500 recent classroom readings and 500 water readings as inputs to the insight functions.

## 7. Optional Arduino hardware path

### Firmware: `hardware/arduino.ino`

The firmware reads three sensor types:

| Sensor | Arduino connection in source | Use |
|---|---|---|
| Ultrasonic distance sensor | Trigger pin 7, echo pin 8 | Measures distance from the sensor to the water surface. |
| PIR motion sensor | Digital pin 4 | Provides a binary motion/occupancy signal. |
| LDR | Analog pin A0 | Provides a raw ADC reading. |

The firmware uses 9600 baud serial communication and an I2C 16×2 LCD. The LCD alternates between water-distance and light/motion information. The serial line format is:

```text
SENSOR,DISTANCE,LDR,MOTION
```

If the ultrasonic measurement is invalid, the distance field is sent as `INVALID`.

### Python bridge: `hardware/arduino_bridge.py`

The bridge:

1. Opens the supplied serial port at 9600 baud.
2. Reads and parses the four-field serial format.
3. Validates the LDR range (0–1023), motion value (0 or 1) and distance field.
4. Sends the latest valid reading as JSON to the backend hardware-reading endpoint at five-second intervals.

The bridge also supports a `--simulate` mode. That mode generates sample sensor lines and exercises the parser locally; its console messages explicitly state that it does not send readings to the hardware endpoint.

## 8. Hardware reading interpretation and limitations

- The PIR signal updates the occupancy state for classroom `C1`.
- The LDR value is retained as a raw ADC reading. The backend explicitly does not treat the raw ADC value as calibrated lux, and it leaves the existing `C1` lux value unchanged until calibration is available.
- A valid ultrasonic distance updates the tank level. The simulator calculates water depth from the configured tank height, derives percentage and estimates litres from the 5,000 L capacity.
- The firmware and Pydantic request schema permit distances up to 400 cm, but the simulator applies a tank-specific upper bound of 200 cm. For this configured tank, readings above 200 cm are rejected by the simulator.
- The bridge's `API_URL` is currently set to `https://aura-twin.onrender.com/api/hardware-reading`. The bridge therefore targets that configured service rather than automatically targeting a locally running FastAPI server.

## 9. Energy calculations and machine-learning components

### Energy estimates

`energy_summary()` calculates estimated connected lighting load from configured room wattages, then estimates energy use and cost using the configured operating hours and tariff. Potential savings are calculated against the case where all configured room lighting loads are active. These are mathematical estimates, not readings from an electricity meter and not ML predictions.

### Classroom occupancy classifier

The application trains a `RandomForestClassifier` when `backend/rules_ml.py` is imported. The model is trained on generated synthetic examples (12,000 samples, fixed random seed 42), not on a labelled campus dataset. Its features are the PIR value and a logarithmic transform of non-negative lux. The configured classifier has 150 trees, maximum depth 10 and balanced class weights.

For each configured room, the prediction function uses the latest stored room reading. It returns an occupancy prediction and confidence, then recommends lights on when the predicted room is occupied and the lux value is below 300.

### Water-level forecaster

The application trains a `RandomForestRegressor` on generated synthetic water-level trajectories (500 trajectories, 100 readings per trajectory, fixed random seed 42). The feature vector uses the three latest water levels and the two adjacent changes. The prediction horizon is 60 seconds, based on a five-second sensor interval.

The final forecast also considers a linear trend calculated from recent history (up to eight readings). The implementation constrains the resulting forecast to follow the recent direction of water movement and produces actual/predicted water-risk alerts.

### ML and validation caveats

- Both models are trained using synthetic data generated in code.
- The source does not show a model evaluation report or validation against measured campus data.
- Model outputs and confidence values should be treated as experimental demonstrations, not validated operational predictions.
- The water forecaster requires at least three historical tank readings before producing a forecast.
- The hardware LDR currently supplies raw ADC counts rather than calibrated lux, so it cannot yet provide a calibrated physical light measurement to the classifier.

## 10. Dependencies and local execution

The inspected `requirements.txt` lists:

- `fastapi`
- `uvicorn[standard]`
- `pydantic`
- `numpy`
- `scikit-learn`

The README's Windows instructions create a virtual environment, install the requirements and start the API with:

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn backend.main:app --reload
```

Then open `http://127.0.0.1:8000` in a browser.

**Hardware bridge dependency note:** `hardware/arduino_bridge.py` imports `serial` (the PySerial package), but PySerial is not listed in the inspected `requirements.txt`. A developer using the physical serial bridge must ensure that this optional dependency is installed. The Arduino firmware also uses the `Wire` and `hd44780` libraries.

## 11. Verified documentation notes and open implementation gaps

1. **Simulation wording:** The README describes the starter version as having all readings simulated. The source code also implements an optional hardware ingestion endpoint and Arduino/Python bridge. This document describes the code's hardware-capable path without claiming that live hardware is connected in the deployed system.
2. **Project naming:** The README heading and simulator snapshot use `AwaazTwin`, while the repository/API/frontend branding uses `AURA-Twin`.
3. **LDR calibration:** Raw LDR ADC readings are stored separately; the backend does not convert them to lux.
4. **Distance bounds:** Firmware/parser/schema allow up to 400 cm, while the configured simulator tank height imposes a 200 cm maximum.
5. **Optional bridge package:** PySerial is imported by the hardware bridge but is absent from `requirements.txt`.
6. **Model validation:** The model training data is synthetic. No empirical model validation results are included in the inspected source snapshot.

These notes describe observed implementation details; resolving them would require separate code/configuration changes and is outside the scope of this documentation file.
