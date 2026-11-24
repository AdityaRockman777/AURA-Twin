# AwaazTwin — Campus Energy & Water Digital Twin

A simulation-first prototype for a campus with 3 classrooms, 2 labs and one water tank.

## Run on Windows (VS Code terminal)

1. Open this folder in VS Code.
2. Create a virtual environment:
   ```powershell
   py -m venv .venv
   .venv\Scripts\Activate.ps1
   ```
   If PowerShell blocks activation, use:
   ```powershell
   .venv\Scripts\python.exe -m pip install -r requirements.txt
   .venv\Scripts\python.exe -m uvicorn backend.main:app --reload
   ```
3. Install dependencies:
   ```powershell
   python -m pip install -r requirements.txt
   ```
4. Start the server:
   ```powershell
   python -m uvicorn backend.main:app --reload
   ```
5. Open http://127.0.0.1:8000

## Run on macOS/Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn backend.main:app --reload
```

## Demo controls

- Overview: live simulated campus status and alerts.
- Rooms: choose a room, change occupancy/lux/light state.
- Water: change tank level and view estimated litres.
- AI & analytics: anomaly demonstration and energy estimate.

## Important demo honesty

All readings in this starter version are SIMULATED. The AI insight is an exploratory anomaly demonstration, not a validated campus prediction model. Replace the simulator with ESP32 telemetry when hardware is ready.

## Editable demonstration assumptions

- Tank capacity: 5,000 L; tank height: 200 cm
- Electricity tariff: ₹8/kWh
- Daily operating time: 8 hours
- Classroom lighting: 400 W per room
- Laboratory lighting: 600 W per room
- Simulation update interval: 5 seconds

These are illustrative values, not measured campus data.
