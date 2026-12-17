

let currentState = null;
let selectedRoom = "C1";
let predictionChart = null;
let activeWaterAlertKeys = new Set();
let lastWaterRiskType = null;

const $ = (id) => document.getElementById(id);

const fmt = (value, digits = 1) =>
  Number.isFinite(Number(value)) ? Number(value).toFixed(digits) : "—";

const pageTitles = {
  overview: "Campus overview",
  rooms: "Classroom monitoring",
  water: "Water resource monitoring",
  insights: "ML Intelligence Centre"
};

async function api(url, options = {}) {
  const response = await fetch(url, {
    headers: { "Content-Type": "application/json" },
    ...options
  });

  if (!response.ok) {
    let message = "Request failed";

    try {
      const data = await response.json();
      message = data.detail || message;
    } catch {}

    throw new Error(message);
  }

  return response.json();
}

function showToast(message) {
  const toast = $("toast");
  if (!toast) return;

  toast.textContent = message;
  toast.classList.add("show");

  clearTimeout(showToast.timer);

  showToast.timer = setTimeout(() => {
    toast.classList.remove("show");
  }, 4000);
}

function navigate(page) {
  document.querySelectorAll(".page").forEach(el =>
    el.classList.remove("active")
  );

  document.querySelectorAll(".nav").forEach(el =>
    el.classList.remove("active")
  );

  const section = $(`page-${page}`);
  if (section) section.classList.add("active");

  const nav = document.querySelector(`.nav[data-page="${page}"]`);
  if (nav) nav.classList.add("active");

  if ($("page-title")) {
    $("page-title").textContent = pageTitles[page] || "AURA-Twin";
  }
}

document.querySelectorAll(".nav").forEach(button => {
  button.addEventListener("click", () => navigate(button.dataset.page));
});

document.querySelectorAll("[data-goto]").forEach(button => {
  button.addEventListener("click", () => navigate(button.dataset.goto));
});

function getTankValue(tank, keys, fallback = 0) {
  for (const key of keys) {
    if (tank && tank[key] !== undefined && tank[key] !== null) {
      return Number(tank[key]);
    }
  }

  return fallback;
}

function getSourceLabel(source) {
  return source === "hardware" ? "LIVE HARDWARE" : "SIMULATION";
}


// ==========================================================
// HARDWARE SOURCE INDICATORS
// ==========================================================

function renderHardwareStatus(state) {
  const hardware = state.hardware || {};
  const rooms = state.rooms || [];
  const tank = state.tank || {};

  const c1 = rooms.find(room => room.id === "C1");

  const c1Live = c1?.source === "hardware";
  const waterLive = tank.source === "hardware";

  const indicators = [
    {
      id: "overview-water-source",
      live: waterLive,
      liveText: "LIVE",
      simulationText: "SIMULATED"
    },
    {
      id: "water-page-source",
      live: waterLive,
      liveText: "LIVE HARDWARE",
      simulationText: "SIMULATED"
    },
    {
      id: "overview-room-source",
      live: c1Live,
      liveText: "LIVE",
      simulationText: "SIMULATED"
    },
    {
      id: "room-page-source",
      live: c1Live,
      liveText: "LIVE HARDWARE",
      simulationText: "SIMULATED"
    }
  ];

  indicators.forEach(item => {
    const element = $(item.id);

    if (element) {
      element.textContent = item.live
        ? item.liveText
        : item.simulationText;
    }
  });

  if ($("hardware-status")) {
    $("hardware-status").textContent =
      c1Live || waterLive
        ? "Hardware connected"
        : "Simulation mode";
  }

  if ($("hardware-classroom-status")) {
    $("hardware-classroom-status").textContent =
      hardware.classroom_source === "hardware"
        ? "Live hardware"
        : "Simulation";
  }

  if ($("hardware-water-status")) {
    $("hardware-water-status").textContent =
      hardware.water_source === "hardware"
        ? "Live hardware"
        : "Simulation";
  }
}


// ==========================================================
// MAIN DASHBOARD
// ==========================================================

function render(state) {
  currentState = state;

  const rooms = state.rooms || [];
  const tank = state.tank || {};
  const energy = state.energy || {};

  const occupied = rooms.filter(room => Boolean(room.occupied)).length;

  const percent = getTankValue(tank, ["percent", "level_percent"]);
  const litres = getTankValue(tank, [
    "litres",
    "volume_litres",
    "volume"
  ]);

  if ($("occupied-count")) {
    $("occupied-count").textContent = `${occupied}/5`;
  }

  if ($("water-main")) {
    $("water-main").textContent = `${fmt(percent, 1)}%`;
  }

  if ($("water-litres")) {
    $("water-litres").textContent =
      `${fmt(litres, 0)} litres estimated`;
  }

  if ($("energy-main")) {
    $("energy-main").textContent =
      `${fmt(energy.energy_kwh ?? energy.daily_energy_kwh, 2)} kWh`;
  }

  if ($("energy-cost")) {
    $("energy-cost").textContent =
      `₹${fmt(energy.estimated_cost ?? energy.daily_cost, 2)} estimated daily cost`;
  }

  if ($("clock")) {
    $("clock").textContent = new Date().toLocaleTimeString("en-IN", {
      hour12: false
    });
  }

  if ($("updated")) {
    $("updated").textContent =
      `Updated ${new Date().toLocaleTimeString("en-IN")}`;
  }

  renderHardwareStatus(state);
  renderRoomOverview(rooms);
  renderRoomControls(rooms);
  renderWater(tank);
  renderWaterAlerts(state.alerts || []);
}


// ==========================================================
// ROOM OVERVIEW
// ==========================================================

function renderRoomOverview(rooms) {
  const container = $("room-overview");
  if (!container) return;

  container.innerHTML = rooms.map(room => {
    const occupied = Boolean(room.occupied);
    const lights = Boolean(room.lights_on);
    const recommended = Boolean(room.recommended_lights_on);
    const hardware = room.source === "hardware";

    const hardwareData = currentState?.hardware || {};

    const sensorText = hardware && room.id === "C1"
      ? `PIR ${occupied ? "DETECTED" : "NO MOTION"} · LDR ADC ${hardwareData.ldr_raw ?? "—"}`
      : `${fmt(room.lux, 0)} lux`;

    return `
      <div class="room-row">
        <div>
          <strong>${room.name || room.id}</strong>
          <span class="room-sub">
            ${occupied ? "Occupied" : "Unoccupied"}
            · ${sensorText}
            · Actual lights ${lights ? "ON" : "OFF"}
            · AI recommends ${recommended ? "ON" : "OFF"}
            · ${getSourceLabel(room.source)}
          </span>
        </div>

        <span class="status ${occupied ? "good" : "warning"}">
          ${occupied ? "OCCUPIED" : "EMPTY"}
        </span>
      </div>
    `;
  }).join("");
}


// ==========================================================
// CLASSROOM STATUS AND LIGHTING DECISION
// ==========================================================

function getRoomDisplay(sample) {
  const occupied = Boolean(sample.predicted_occupied);
  const lux = Number(sample.lux);

  // High ambient light + occupied:
  // The room remains OCCUPIED, but lights should be OFF.

  if (lux >= 300 && occupied) {
    return {
      cls: "occupied",
      label: "OCCUPIED",
      lightingStatus: "HIGH LUX",
      recommendation: "TURN OFF",
      wasted: false
    };
  }

  // High ambient light + empty:
  // Show HIGH LUX in blue and recommend lights OFF.

  if (lux >= 300 && !occupied) {
    return {
      cls: "high-lux",
      label: "HIGH LUX",
      lightingStatus: "HIGH LUX",
      recommendation: "TURN OFF",
      wasted: false
    };
  }

  // Low ambient light + occupied:
  // Show LOW LUX in amber and recommend lights ON.

  if (lux < 300 && occupied) {
    return {
      cls: "low-lux",
      label: "LOW LUX",
      lightingStatus: "LOW LUX",
      recommendation: "TURN ON",
      wasted: false
    };
  }

  // Low ambient light + empty:
  // Show EMPTY in red. No need to turn lights ON.

  return {
    cls: "empty",
    label: "EMPTY",
    lightingStatus: "LOW LUX",
    recommendation: "NONE",
    wasted: false
  };
}


// ==========================================================
// LIGHTING DECISION FOR ROOM SIMULATION PREVIEW
// ==========================================================

function getLightingDecision(occupied, lux) {
  if (lux >= 300) {
    return {
      recommended: false,
      label: occupied ? "OCCUPIED" : "HIGH LUX",
      recommendation: "TURN OFF",
      description:
        occupied
          ? "The room is occupied and ambient light is sufficient. Turning lights OFF is recommended."
          : "The room is empty and ambient light is high. Turning lights OFF is recommended."
    };
  }

  if (occupied) {
    return {
      recommended: true,
      label: "LOW LUX",
      recommendation: "TURN ON",
      description:
        "The room is occupied and ambient light is below 300 lux. Turning lights ON is recommended."
    };
  }

  return {
    recommended: false,
    label: "EMPTY",
    recommendation: "NONE",
    description:
      "The room is empty and ambient light is low. No lighting recommendation is needed."
  };
}


// ==========================================================
// ROOM MONITORING AND SIMULATION CONTROLS
// ==========================================================

function renderRoomControls(rooms) {
  const selector = $("room-selector");
  const detail = $("room-detail");

  if (!selector || !detail || !rooms.length) return;

  if (!rooms.some(room => room.id === selectedRoom)) {
    selectedRoom = rooms[0].id;
  }

  selector.innerHTML = rooms.map(room => `
    <button
      class="room-select-item ${room.id === selectedRoom ? "active" : ""}"
      data-room="${room.id}"
    >
      <b>${room.name || room.id}</b>
      <small>
        ${room.occupied ? "Occupied" : "Unoccupied"}
        · ${fmt(room.lux, 0)} lux
        · ${getSourceLabel(room.source)}
      </small>
    </button>
  `).join("");

  selector.querySelectorAll("[data-room]").forEach(button => {
    button.addEventListener("click", () => {
      selectedRoom = button.dataset.room;
      renderRoomControls(rooms);
    });
  });

  const room = rooms.find(item => item.id === selectedRoom);
  if (!room) return;

  const hardware = room.source === "hardware";
  const hardwareData = currentState?.hardware || {};

  const currentLux = Number(room.lux ?? 0);
  const actualLights = Boolean(room.lights_on);

  const decision = getLightingDecision(
    Boolean(room.occupied),
    currentLux
  );

  const sensorDisplay = hardware && room.id === "C1"
    ? `
      <div class="room-detail-stat">
        <span>PIR motion sensor</span>
        <b>${room.occupied ? "Motion detected" : "No motion"}</b>
      </div>

      <div class="room-detail-stat">
        <span>LDR raw ADC</span>
        <b>${hardwareData.ldr_raw ?? "—"} / 1023</b>
      </div>
    `
    : `
      <div class="room-detail-stat">
        <span>Ambient light</span>
        <b>${fmt(currentLux, 1)} lux</b>
      </div>
    `;

  detail.innerHTML = `
    <div class="panel-head">
      <div>
        <h3>${room.name || room.id}</h3>
        <p>
          ${hardware
            ? "Live hardware readings"
            : "Live simulated sensor readings"}
        </p>
      </div>

      <span class="sensor-chip">
        ${getSourceLabel(room.source)}
      </span>
    </div>

    <div class="room-detail-grid">
      <div class="room-detail-stat">
        <span>PIR occupancy</span>
        <b>${room.occupied ? "Occupied" : "Unoccupied"}</b>
      </div>

      ${sensorDisplay}

      <div class="room-detail-stat">
        <span>Actual light state</span>
        <b>${actualLights ? "ON" : "OFF"}</b>
      </div>

      <div class="room-detail-stat">
        <span>Lighting recommendation</span>
        <b>${decision.label} · ${decision.recommendation}</b>
      </div>
    </div>

    <div class="room-controls">
      <b>${hardware ? "Hardware monitoring" : "Simulation controls"}</b>

      ${
        hardware
          ? `
            <p>
              Live sensor data is being received.
              Simulation controls are disabled while hardware is connected.
            </p>
          `
          : `
            <div class="control-row">
              <label for="room-occupied">
                Occupancy detected
                <input
                  type="checkbox"
                  id="room-occupied"
                  ${room.occupied ? "checked" : ""}
                >
              </label>
            </div>

            <div class="control-row">
              <label for="room-lux">
                Ambient light
                <b id="room-lux-value">${fmt(currentLux, 0)} lux</b>
              </label>

              <input
                type="range"
                id="room-lux"
                min="0"
                max="1000"
                step="5"
                value="${currentLux}"
              >
            </div>

            <div id="room-preview" class="prediction-card">
              <b>${decision.label} · ${decision.recommendation}</b>
              <p>${decision.description}</p>
              <p>Actual lights remain ${actualLights ? "ON" : "OFF"}.</p>
            </div>

            <button class="primary-button" id="apply-room">
              Apply room simulation
            </button>
          `
      }
    </div>
  `;

  if (hardware) return;

  const occupiedInput = $("room-occupied");
  const luxInput = $("room-lux");

  function updatePreview() {
    const nextOccupied = occupiedInput.checked;
    const nextLux = Number(luxInput.value);

    const nextDecision = getLightingDecision(nextOccupied, nextLux);

    $("room-lux-value").textContent = `${nextLux} lux`;

    $("room-preview").innerHTML = `
      <b>${nextDecision.label} · ${nextDecision.recommendation}</b>
      <p>${nextDecision.description}</p>
      <p>Actual lights remain ${actualLights ? "ON" : "OFF"}.</p>
    `;
  }

  occupiedInput.addEventListener("change", updatePreview);
  luxInput.addEventListener("input", updatePreview);

  $("apply-room").addEventListener("click", async () => {
    try {
      await api(`/api/rooms/${room.id}`, {
        method: "POST",
        body: JSON.stringify({
          occupied: occupiedInput.checked,
          lux: Number(luxInput.value)
        })
      });

      showToast(`${room.name || room.id} simulation updated.`);
      await refresh(false);

    } catch (error) {
      showToast(error.message);
    }
  });
}


// ==========================================================
// WATER MONITORING
// ==========================================================

function renderWater(tank) {
  const percent = Math.max(
    0,
    Math.min(
      100,
      getTankValue(tank, ["percent", "level_percent"])
    )
  );

  const litres = getTankValue(tank, [
    "litres",
    "volume_litres",
    "volume"
  ]);

  const depth = getTankValue(tank, [
    "depth_cm",
    "water_depth_cm"
  ]);

  const distance = getTankValue(tank, [
    "distance_cm",
    "sensor_distance_cm"
  ]);

  const hardwareConnected = tank.source === "hardware";
  const sourceLabel = getSourceLabel(tank.source);

  ["tank-water", "big-water"].forEach(id => {
    if ($(id)) {
      $(id).style.height = `${percent}%`;
    }
  });

  if ($("tank-percent")) {
    $("tank-percent").textContent = `${fmt(percent, 1)}%`;
  }

  if ($("water-big-percent")) {
    $("water-big-percent").textContent = `${fmt(percent, 1)}%`;
  }

  if ($("water-big-litres")) {
    $("water-big-litres").textContent =
      `${fmt(litres, 0)} litres · ${sourceLabel}`;
  }

  if ($("tank-litres-side")) {
    $("tank-litres-side").textContent = `${fmt(litres, 0)} L`;
  }

  if ($("tank-depth")) {
    $("tank-depth").textContent = `${fmt(depth, 1)} cm`;
  }

  if ($("tank-distance")) {
    $("tank-distance").textContent = `${fmt(distance, 1)} cm`;
  }

  if ($("water-depth-calc")) {
    $("water-depth-calc").textContent = `${fmt(depth, 1)} cm`;
  }

  if ($("water-distance-calc")) {
    $("water-distance-calc").textContent = `${fmt(distance, 1)} cm`;
  }

  if ($("water-volume-calc")) {
    $("water-volume-calc").textContent = `${fmt(litres, 0)} L`;
  }

  if ($("tank-slider")) {
    $("tank-slider").disabled = hardwareConnected;

    if (document.activeElement !== $("tank-slider")) {
      $("tank-slider").value = percent;

      if ($("slider-value")) {
        $("slider-value").textContent = `${fmt(percent, 0)}%`;
      }
    }
  }

  if ($("apply-tank")) {
    $("apply-tank").disabled = hardwareConnected;
  }
}

function renderWaterAlerts(alerts = []) {
  const currentKeys = new Set();

  alerts.forEach(alert => {
    const key =
      `${alert.type || alert.level || "alert"}:${alert.message || alert.change || ""}`;

    currentKeys.add(key);

    if (!activeWaterAlertKeys.has(key)) {
      const message =
        alert.message ||
        alert.description ||
        "A water-level alert has been detected.";

      showToast(message);
    }
  });

  activeWaterAlertKeys = currentKeys;
}

if ($("tank-slider")) {
  $("tank-slider").addEventListener("input", event => {
    if ($("slider-value")) {
      $("slider-value").textContent = `${event.target.value}%`;
    }
  });
}

if ($("apply-tank")) {
  $("apply-tank").addEventListener("click", async () => {
    try {
      if (currentState?.tank?.source === "hardware") {
        showToast("Tank simulation is disabled while hardware is connected.");
        return;
      }

      const percent = Number($("tank-slider").value);

      await api("/api/tank", {
        method: "POST",
        body: JSON.stringify({ percent })
      });

      showToast("Simulated tank level updated.");
      await refresh(false);

    } catch (error) {
      showToast(error.message);
    }
  });
}

if ($("water-mode")) {
  $("water-mode").addEventListener("change", async event => {
    try {
      await api("/api/water-mode", {
        method: "POST",
        body: JSON.stringify({ mode: event.target.value })
      });

      showToast(
        `Water simulation mode: ${event.target.selectedOptions[0].text}`
      );

      await refresh(false);

    } catch (error) {
      showToast(error.message);
    }
  });
}


// ==========================================================
// CLASSROOM OCCUPANCY CIRCLES
// ==========================================================

function renderAnomalyCircles(samples) {
  const box = $("anomaly-circles");
  if (!box) return;

  // Always render all five monitored spaces in this order.
  const roomIds = ["C1", "C2", "C3", "L1", "L2"];
  const results = Array.isArray(samples) ? samples : [];

  box.innerHTML = roomIds.map(id => {
    const sample = results.find(item =>
      (item.room || item.room_id) === id
    );

    // Missing or unavailable ML result.
    if (
      !sample ||
      sample.status === "waiting" ||
      sample.status === "error"
    ) {
      return `
        <div class="circle-item">
          <div class="anomaly-circle waiting">
            <span>WAITING</span>
          </div>
          <small class="room-id">${id}</small>
        </div>
      `;
    }

    const display = getRoomDisplay(sample);

    const tip =
      `${id}: ${display.label} · ` +
      `${fmt(sample.lux, 0)} lux · ` +
      `Recommendation: ${display.recommendation}`;

    return `
      <div class="circle-item">
        <div
          class="anomaly-circle ${display.cls}"
          title="${tip}"
        >
          <span>${display.label}</span>
        </div>

        <small class="room-id">${id}</small>
      </div>
    `;
  }).join("");
}


// ==========================================================
// ML INTELLIGENCE CENTRE
// ==========================================================

function renderML(ai) {
  if (!ai || !ai.classroom) {
    throw new Error("Classroom ML results are missing.");
  }

  const classroom = ai.classroom;
  const prediction = ai.tank_prediction || {};

  const samples = Array.isArray(classroom.samples)
    ? classroom.samples
    : [];

  renderAnomalyCircles(samples);

  const occupiedCount = Number(classroom.occupied_count || 0);
  const emptyCount = Number(classroom.empty_count || 0);

  const waitingCount = samples.filter(sample =>
    sample.status === "waiting" ||
    sample.status === "error"
  ).length;

  if ($("anomaly-card")) {
    $("anomaly-card").innerHTML = `
      <div class="ai-symbol">⌁</div>
      <b>${
        waitingCount > 0
          ? "Analysing classroom occupancy"
          : `${occupiedCount} classroom(s) occupied`
      }</b>
      <p>${
        waitingCount > 0
          ? "Waiting for complete classroom predictions."
          : `${emptyCount} classroom(s) empty. ML occupancy prediction is active.`
      }</p>
    `;
  }

  if ($("alert-count")) {
    $("alert-count").textContent = emptyCount;
  }

  if ($("alert-chip")) {
    $("alert-chip").textContent =
      `${occupiedCount} occupied · ${emptyCount} empty`;
  }

  if ($("anomaly-status")) {
    $("anomaly-status").textContent =
      waitingCount > 0 ? "Analysing" : "ML active";
  }

  if ($("anomaly-summary")) {
    $("anomaly-summary").textContent =
      `${occupiedCount} occupied · ${emptyCount} empty`;
  }

  if ($("overview-anomaly")) {
    $("overview-anomaly").innerHTML = `
      <div class="ai-symbol">⌁</div>
      <b>Classroom Occupancy ML</b>
      <p>
        ${occupiedCount} occupied and ${emptyCount} empty classrooms.
      </p>
    `;
  }

  const predictedPercent = Number(prediction.predicted_percent);

  if (Number.isFinite(predictedPercent)) {
    if ($("predicted-level")) {
      $("predicted-level").textContent =
        `${fmt(predictedPercent, 1)}%`;
    }

    if ($("prediction-trend")) {
      $("prediction-trend").textContent =
        prediction.message || "Forecast for the next 60 seconds";
    }

    if ($("overview-prediction")) {
      $("overview-prediction").innerHTML = `
        <div class="ai-symbol">↗</div>
        <b>Random Forest</b>
        <p>
          Predicted tank level:
          ${fmt(predictedPercent, 1)}% after 60 seconds.
        </p>
      `;
    }
  }

  renderAnomalyList(
    currentState?.rooms || [],
    new Set(),
    samples
  );

  notifyWaterRisk(prediction.water_risk);
  renderPredictionCards(prediction);
  drawPredictionChart(ai.tank_history || [], prediction);
  renderEventHistory(ai.events || [], samples);
}


// ==========================================================
// CLASSROOM ML LIST
// ==========================================================

function renderAnomalyList(rooms, flaggedRooms, samples) {
  let container = $("anomaly-chart");

  if (!container) return;

  if (container.tagName === "CANVAS") {
    const replacement = document.createElement("div");
    replacement.id = "anomaly-chart";
    replacement.className = container.className;
    container.replaceWith(replacement);
    container = replacement;
  }

  if (!samples || !samples.length) {
    container.innerHTML = `
      <div class="empty-note">
        Waiting for classroom ML predictions.
      </div>
    `;
    return;
  }

  const roomMap = new Map(
    rooms.map(room => [room.id, room])
  );

  container.innerHTML = samples.map(sample => {
    const roomId = sample.room || sample.room_id;
    const room = roomMap.get(roomId);

    const waiting =
      sample.status === "waiting" ||
      sample.status === "error";

    const display = waiting ? null : getRoomDisplay(sample);

    const status = waiting ? "WAITING" : display.label;

    const statusColor = waiting
      ? "#999999"
      : display.label === "OCCUPIED"
        ? "#83bd91"
        : display.label === "LOW LUX"
          ? "#d5b477"
          : display.label === "HIGH LUX"
            ? "#4b9bd4"
            : "#e16f70";

    const explanation = waiting
      ? sample.message || "Room data unavailable."
      : `${fmt(sample.lux, 0)} lux · ` +
        `Confidence ${fmt(sample.occupancy_confidence, 1)}% · ` +
        `Lighting recommendation: ${display.recommendation}`;

    return `
      <div style="
        display:flex;
        align-items:center;
        gap:12px;
        padding:12px 14px;
        margin-bottom:8px;
        border:1px solid rgba(255,255,255,.07);
        border-radius:10px;
        background:rgba(255,255,255,.025);
      ">

        <span style="
          width:9px;
          height:9px;
          min-width:9px;
          border-radius:50%;
          background:${statusColor};
        "></span>

        <div style="flex:1; min-width:0;">
          <div style="
            color:#eeeeee;
            font-size:13px;
            font-weight:600;
            margin-bottom:4px;
          ">
            ${room?.name || roomId}
          </div>

          <div style="
            color:#999999;
            font-size:11px;
          ">
            ${explanation}
          </div>
        </div>

        <span style="
          color:${statusColor};
          font-size:10px;
          font-weight:600;
          white-space:nowrap;
        ">
          ${status}
        </span>

      </div>
    `;
  }).join("");
}


// ==========================================================
// WATER LEVEL ALERTS
// ==========================================================

function notifyWaterRisk(risk) {
  if (!risk || !risk.alert) {
    lastWaterRiskType = null;
    return;
  }

  if (risk.alert_type !== lastWaterRiskType) {
    lastWaterRiskType = risk.alert_type;
    showToast(risk.message);
  }
}


// ==========================================================
// WATER PREDICTION CARDS
// ==========================================================

function renderPredictionCards(prediction) {
  const current = Number(prediction.current_percent);
  const predicted = Number(prediction.predicted_percent);
  const horizon = Number(prediction.horizon_seconds || 60);

  let html = "";

  if (!Number.isFinite(predicted)) {
    html = `
      <b>Waiting for prediction</b>
      <p>
        At least three historical tank readings are needed
        before the model can make a forecast.
      </p>
    `;
  } else {
    html = `
      <b>Random Forest forecast</b>

      <div class="prediction-value">
        ${fmt(predicted, 1)}%
      </div>

      <p>
        Current level: ${fmt(current, 1)}%.
        Estimated level after ${horizon} seconds:
        ${fmt(predicted, 1)}%.
      </p>

      <p>
        ${prediction.message ||
          "This is an experimental model forecast based on recent tank readings."}
      </p>
    `;
  }

  const risk = prediction.water_risk || {};

  if (risk.alert) {
    const riskClass = risk.status === "critical"
      ? "water-alert-critical"
      : "water-alert-warning";

    html += `
      <span class="water-alert ${riskClass}">
        ${risk.message}
      </span>
    `;
  }

  ["prediction-card", "prediction-card-insights"].forEach(id => {
    if ($(id)) {
      $(id).innerHTML = html;
    }
  });
}


// ==========================================================
// WATER PREDICTION GRAPH
// ==========================================================

function drawPredictionChart(history, prediction) {
  const canvas = $("prediction-chart");

  if (!canvas || typeof Chart === "undefined") return;

  const values = (history || [])
    .map(Number)
    .filter(Number.isFinite);

  if (!values.length) return;

  const predicted = Number(prediction.predicted_percent);
  const current = Number(prediction.current_percent);

  const labels = values.map(
    (_, index) => `Reading ${index + 1}`
  );

  labels.push("+60 sec");

  const actualData = [...values, null];

  const forecastData = Array(values.length).fill(null);

  forecastData[forecastData.length - 1] =
    Number.isFinite(current)
      ? current
      : values[values.length - 1];

  forecastData.push(
    Number.isFinite(predicted) ? predicted : null
  );

  if (predictionChart) {
    predictionChart.destroy();
  }

  predictionChart = new Chart(canvas, {
    type: "line",

    data: {
      labels,

      datasets: [
        {
          label: "Actual water level",
          data: actualData,
          borderColor: "#4b9bd4",
          backgroundColor: "rgba(75,155,212,.12)",
          borderWidth: 2.5,
          pointRadius: 2,
          tension: .3,
          spanGaps: false
        },

        {
          label: "Random Forest prediction",
          data: forecastData,
          borderColor: "#d5b477",
          backgroundColor: "#d5b477",
          borderWidth: 3,
          pointRadius: 5,
          pointBackgroundColor: "#d5b477",
          tension: 0,
          spanGaps: false
        }
      ]
    },

    options: {
      responsive: true,
      maintainAspectRatio: false,

      interaction: {
        intersect: false,
        mode: "index"
      },

      plugins: {
        legend: {
          display: true,

          labels: {
            color: "#bcbcbc",
            boxWidth: 13,
            padding: 15,
            font: { size: 10 }
          }
        },

        tooltip: {
          callbacks: {
            label: context =>
              `${context.dataset.label}: ${fmt(context.parsed.y, 1)}%`
          }
        }
      },

      scales: {
        x: {
          ticks: {
            color: "#888",
            maxTicksLimit: 7
          },

          grid: {
            color: "rgba(255,255,255,.045)"
          }
        },

        y: {
          min: 0,
          max: 100,

          ticks: {
            color: "#888",
            callback: value => `${value}%`
          },

          grid: {
            color: "rgba(255,255,255,.07)"
          }
        }
      }
    }
  });
}


// ==========================================================
// CLASSROOM ML HISTORY
// ==========================================================

function renderEventHistory(events, samples) {
  const container = $("event-history");
  if (!container) return;

  if (!samples || !samples.length) {
    container.innerHTML = `
      <div class="empty-note">
        Waiting for classroom ML predictions.
      </div>
    `;
    return;
  }

  container.innerHTML = samples.map(sample => {
    const roomId = sample.room || sample.room_id;

    const waiting =
      sample.status === "waiting" ||
      sample.status === "error";

    const display = waiting ? null : getRoomDisplay(sample);

    const status = waiting ? "WAITING" : display.label;

    const description = waiting
      ? sample.message || "Prediction unavailable."
      : `${fmt(sample.lux, 0)} lux · ` +
        `Confidence ${fmt(sample.occupancy_confidence, 1)}% · ` +
        `Lighting recommendation: ${display.recommendation}`;

    const statusClass = waiting
      ? "warning"
      : display.label === "OCCUPIED"
        ? "good"
        : display.label === "LOW LUX"
          ? "warning"
          : display.label === "HIGH LUX"
            ? "info"
            : "danger";

    return `
      <div class="event-row">
        <div>
          <strong>${roomId} · ${status}</strong>
          <small>${description}</small>
        </div>

        <span class="status ${statusClass}">
          ${status}
        </span>
      </div>
    `;
  }).join("");
}


// ==========================================================
// ENERGY ANALYTICS
// ==========================================================

async function loadInsights() {
  try {
    const data = await api("/api/analytics");
    const energy = data.energy || {};

    if ($("analytics-kwh")) {
      $("analytics-kwh").textContent =
        `${fmt(energy.energy_kwh ?? energy.daily_energy_kwh, 2)} kWh`;
    }

    if ($("analytics-waste")) {
      $("analytics-waste").textContent =
        `${fmt(energy.potential_savings_kwh, 2)} kWh`;
    }

    if ($("analytics-waste-cost")) {
      $("analytics-waste-cost").textContent =
        `₹${fmt(energy.potential_savings_cost, 2)} potential estimated savings`;
    }

    renderEnergyBars(currentState?.rooms || [], energy);

  } catch (error) {
    console.error("Analytics error:", error);
  }
}

function renderEnergyBars(rooms, energy) {
  const container = $("energy-bars");

  if (!container || !rooms.length) return;

  const loads = rooms.map(room => ({
    id: room.id,

    watts: room.lights_on
      ? (room.id.startsWith("L") ? 600 : 400)
      : 0
  }));

  const max = Math.max(
    1,
    ...loads.map(item => item.watts)
  );

  container.innerHTML = loads.map(item => `
    <div class="energy-row">
      <span>${item.id}</span>

      <div class="energy-track">
        <div
          class="energy-fill"
          style="width:${(item.watts / max) * 100}%"
        ></div>
      </div>

      <b>${item.watts} W</b>
    </div>
  `).join("");
}


// ==========================================================
// REFRESH
// ==========================================================

async function refresh(tick = false) {
  try {
    const state = tick
      ? await api("/api/tick", { method: "POST" })
      : await api("/api/state");

    render(state);

    try {
      const ai = await api("/api/ai");

      renderML(ai);

    } catch (error) {
      console.error("ML analysis error:", error);

      renderAnomalyCircles([]);

      if ($("anomaly-card")) {
        $("anomaly-card").innerHTML = `
          <div class="ai-symbol">⌁</div>
          <b>Classroom ML unavailable</b>
          <p>Check the backend classroom prediction response.</p>
        `;
      }

      if ($("anomaly-status")) {
        $("anomaly-status").textContent = "Model unavailable";
      }

      if ($("anomaly-summary")) {
        $("anomaly-summary").textContent =
          "Could not retrieve classroom ML predictions.";
      }

      const chart = $("anomaly-chart");

      if (chart) {
        chart.innerHTML = `
          <div class="empty-note">
            Classroom ML predictions unavailable.
            Check the backend terminal.
          </div>
        `;
      }
    }

    await loadInsights();

  } catch (error) {
    console.error("Dashboard refresh error:", error);

    showToast(
      "Could not connect to the backend. Check that the server is running."
    );
  }
}


// ==========================================================
// START DASHBOARD
// ==========================================================

refresh(false);

setInterval(() => refresh(true), 5000);


