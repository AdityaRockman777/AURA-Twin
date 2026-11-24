
let currentState = null;
let selectedRoom = "C1";

let anomalyChart = null;
let predictionChart = null;

const $ = (id) => document.getElementById(id);

const fmt = (n, d = 1) => Number(n).toFixed(d);


// ==========================================================
// NAVIGATION
// ==========================================================

document.querySelectorAll(".nav").forEach(button => {
  button.addEventListener("click", () => {
    showPage(button.dataset.page);
  });
});

document.querySelectorAll("[data-goto]").forEach(button => {
  button.addEventListener("click", () => {
    showPage(button.dataset.goto);
  });
});


function showPage(page) {

  document.querySelectorAll(".page").forEach(p => {
    p.classList.remove("active");
  });

  document.querySelectorAll(".nav").forEach(n => {
    n.classList.toggle("active", n.dataset.page === page);
  });

  const selectedPage = $("page-" + page);

  if (selectedPage) {
    selectedPage.classList.add("active");
  }

  const titles = {
    overview: "Campus overview",
    rooms: "Classroom monitoring",
    water: "Water tank digital twin",
    insights: "ML intelligence centre"
  };

  $("page-title").textContent = titles[page] || "AURA-Twin";

  if (page === "rooms" && currentState) {
    renderRoomControls(currentState.rooms);
  }

  if (page === "insights") {
    loadInsights();
  }
}


// ==========================================================
// API CONNECTION
// ==========================================================

async function api(path, options = {}) {

  const response = await fetch(path, {
    headers: {
      "Content-Type": "application/json"
    },
    ...options
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({}));
    throw new Error(error.detail || "API request failed");
  }

  return response.json();
}


// ==========================================================
// MAIN REFRESH
// ==========================================================

async function refresh(tick = false) {

  try {

    currentState = tick
      ? await api("/api/tick", { method: "POST" })
      : await api("/api/state");

    render(currentState);

    $("clock").textContent =
      new Date().toLocaleTimeString();

    $("updated").textContent =
      "Updated " + new Date(currentState.timestamp).toLocaleTimeString();

    // Get the latest machine-learning results.
    try {
      const ai = await api("/api/ai");
      renderML(ai);
    } catch (error) {
      console.error("ML API error:", error);
    }

  } catch (error) {

    $("updated").textContent = "Backend not connected";

    console.error("Dashboard error:", error);
  }
}


// ==========================================================
// CAMPUS OVERVIEW
// ==========================================================

function render(state) {

  const rooms = state.rooms;
  const tank = state.tank;
  const energy = state.energy;

  $("occupied-count").textContent =
    rooms.filter(room => room.occupied).length;

  $("water-main").textContent =
    fmt(tank.percent, 0) + "%";

  $("water-litres").textContent =
    tank.litres.toLocaleString() + " litres estimated";

  $("energy-main").textContent =
    fmt(energy.estimated_daily_kwh, 1) + " kWh";

  $("energy-cost").textContent =
    "₹" + fmt(energy.estimated_daily_cost, 0) +
    " estimated daily cost";


  // Room overview

  $("room-overview").innerHTML = rooms.map(room => `
    <div class="room-row">

      <div>
        <span class="room-name">${room.name}</span>

        <span class="room-sub">
          ${room.type} · ${room.lights_on ? "Lights ON" : "Lights OFF"}
        </span>
      </div>

      <span class="status ${room.occupied ? "occupied" : "empty"}">
        ${room.occupied ? "Occupied" : "Empty"}
      </span>

      <span class="lux">
        ${Math.round(room.lux)} lux
      </span>

    </div>
  `).join("");


  // Small tank visual

  $("tank-water").style.height = tank.percent + "%";

  $("tank-percent").textContent =
    fmt(tank.percent, 0) + "%";

  $("tank-litres-side").textContent =
    tank.litres.toLocaleString() + " L";

  $("tank-depth").textContent =
    tank.depth_cm + " cm";

  $("tank-distance").textContent =
    tank.distance_cm + " cm";


  // Tank controls

  $("tank-slider").value = tank.percent;

  $("slider-value").textContent =
    fmt(tank.percent, 0) + "%";

  renderWater(tank);


  if ($("page-rooms").classList.contains("active")) {
    renderRoomControls(rooms);
  }
}


// ==========================================================
// LARGE WATER TANK VISUALIZATION
// ==========================================================

function renderWater(tank) {

  if (!$("big-water")) return;

  $("big-water").style.height =
    tank.percent + "%";

  $("water-big-percent").textContent =
    fmt(tank.percent, 1) + "%";

  $("water-big-litres").textContent =
    tank.litres.toLocaleString() + " litres";

  $("water-depth-calc").textContent =
    tank.depth_cm + " cm";

  $("water-distance-calc").textContent =
    tank.distance_cm + " cm";

  $("water-volume-calc").textContent =
    tank.litres.toLocaleString() + " L";
}


// ==========================================================
// CLASSROOM MONITORING
// ==========================================================

function renderRoomControls(rooms) {

  $("room-selector").innerHTML = rooms.map(room => `
    <button
      class="room-choice ${room.id === selectedRoom ? "selected" : ""}"
      data-room="${room.id}"
    >

      <b>${room.name}</b>

      <small>
        ${room.type} · ${room.occupied ? "Occupied" : "Unoccupied"}
      </small>

    </button>
  `).join("");


  document.querySelectorAll("[data-room]").forEach(button => {

    button.addEventListener("click", () => {

      selectedRoom = button.dataset.room;

      renderRoomControls(currentState.rooms);

    });

  });


  const room = rooms.find(r => r.id === selectedRoom);

  if (!room) return;


  $("room-detail").innerHTML = `

    <div class="detail-title">${room.name}</div>

    <p class="room-sub">
      ${room.type} · Simulated ESP32 sensor node ${room.id}
    </p>

    <div class="detail-grid">

      <div class="detail-stat">
        <span>Occupancy · PIR</span>
        <b>${room.occupied ? "YES" : "NO"}</b>
      </div>

      <div class="detail-stat">
        <span>Ambient light · BH1750</span>
        <b>${Math.round(room.lux)} lux</b>
      </div>

      <div class="detail-stat">
        <span>Lighting state</span>
        <b>${room.lights_on ? "ON" : "OFF"}</b>
      </div>

    </div>

    <div class="control-row">

      <label for="occupancy-control">
        Simulate movement / occupancy
      </label>

      <input
        class="toggle"
        id="occupancy-control"
        type="checkbox"
        ${room.occupied ? "checked" : ""}
      />

    </div>


    <div class="control-row">

      <label for="lux-control">
        Ambient light intensity
      </label>

      <input
        id="lux-control"
        type="range"
        min="0"
        max="1000"
        value="${room.lux}"
      />

      <b id="lux-value">${Math.round(room.lux)} lux</b>

    </div>


    <div class="control-row">

      <label for="light-control">
        Virtual room lights
      </label>

      <input
        class="toggle"
        id="light-control"
        type="checkbox"
        ${room.lights_on ? "checked" : ""}
      />

    </div>


    <button class="primary-button" id="save-room">
      Apply room simulation
    </button>

    <div class="fine-print">
      Configured lighting load: ${room.load_w} W.
      Sensor readings are used as inputs for ML analysis.
    </div>

  `;


  $("lux-control").addEventListener("input", event => {

    $("lux-value").textContent =
      event.target.value + " lux";

  });


  $("save-room").addEventListener("click", async () => {

    try {

      await api("/api/rooms/" + room.id, {
        method: "POST",

        body: JSON.stringify({
          occupied: $("occupancy-control").checked,
          lux: Number($("lux-control").value),
          lights_on: $("light-control").checked
        })
      });

      await refresh(false);

      showToast("Room simulation updated");

    } catch (error) {

      alert(error.message);

    }

  });

}


// ==========================================================
// WATER TANK CONTROLS
// ==========================================================

$("tank-slider").addEventListener("input", event => {

  $("slider-value").textContent =
    event.target.value + "%";

});


$("apply-tank").addEventListener("click", async () => {

  try {

    await api("/api/tank", {
      method: "POST",

      body: JSON.stringify({
        percent: Number($("tank-slider").value)
      })
    });

    await refresh(false);

    showToast("Tank level updated");

  } catch (error) {

    alert(error.message);

  }

});


// ==========================================================
// MACHINE LEARNING RESULTS
// ==========================================================

function renderML(ai) {

  const anomaly = ai.anomaly;
  const prediction = ai.tank_prediction;


  // Isolation Forest summary

  $("alert-count").textContent =
    anomaly.anomaly_count ?? 0;

  $("alert-chip").textContent =
    anomaly.status === "flagged"
      ? "Unusual patterns detected"
      : anomaly.status === "normal"
        ? "No anomalies detected"
        : "Collecting readings";


  $("overview-anomaly").innerHTML = `
    <div class="ai-symbol">⌁</div>

    <b>Isolation Forest</b>

    <p>${anomaly.message}</p>
  `;


  $("anomaly-status").textContent =
    anomaly.status === "flagged"
      ? "Anomaly detected"
      : anomaly.status === "normal"
        ? "Normal patterns"
        : "Collecting";


  $("anomaly-summary").textContent =
    `${anomaly.anomaly_count ?? 0} unusual / ${anomaly.normal_count ?? 0} normal readings`;


  $("anomaly-card").innerHTML = `
    <div class="ai-symbol">⌁</div>

    <b>
      ${anomaly.status === "flagged"
        ? "Unusual sensor patterns detected"
        : anomaly.status === "normal"
          ? "No unusual patterns detected"
          : "Collecting sensor readings"}
    </b>

    <p>${anomaly.message}</p>

    <small>
      Normal observations: ${anomaly.normal_count ?? 0}
      · Anomalies: ${anomaly.anomaly_count ?? 0}
    </small>
  `;


  // Random Forest summary

  if (prediction.predicted_percent !== null) {

    $("predicted-level").textContent =
      fmt(prediction.predicted_percent, 1) + "%";

    $("prediction-trend").textContent =
      prediction.trend;

  } else {

    $("predicted-level").textContent = "—";

    $("prediction-trend").textContent =
      "Collecting historical readings";

  }


  $("overview-prediction").innerHTML = `
    <div class="ai-symbol">↗</div>

    <b>Random Forest</b>

    <p>${prediction.message}</p>
  `;


  $("prediction-card").innerHTML = `
    <b>${prediction.label}</b>

    <p>${prediction.message}</p>

    <p>
      <strong>Current level:</strong>
      ${prediction.current_percent}%
    </p>

    <p>
      <strong>Predicted next level:</strong>
      ${prediction.predicted_percent !== null
        ? prediction.predicted_percent + "%"
        : "Collecting readings"}
    </p>

    <small class="fine-print">
      ${prediction.disclaimer}
    </small>
  `;


  // Draw both charts

  drawAnomalyChart(anomaly.samples || []);

  drawPredictionChart(
    ai.tank_history || [],
    prediction.predicted_percent
  );


  // Model history

  const samples = anomaly.samples || [];

  $("event-history").innerHTML = samples.length
    ? samples.map(sample => `
        <div class="event-row">

          <time>${sample.room_id}</time>

          <b>
            ${sample.classification.toUpperCase()}
          </b>

          <p>
            ${sample.lux} lux ·
            Occupancy: ${sample.occupied ? "Yes" : "No"} ·
            Model score: ${sample.score}
          </p>

        </div>
      `).join("")
    : `<div class="empty-note">Waiting for sensor readings.</div>`;

}


// ==========================================================
// ISOLATION FOREST CHART
// ==========================================================

function drawAnomalyChart(samples) {

  const canvas = $("anomaly-chart");

  if (!canvas || typeof Chart === "undefined") return;


  const normalPoints = samples
    .filter(s => s.classification === "normal")
    .map(s => ({
      x: s.lux,
      y: s.score
    }));


  const anomalyPoints = samples
    .filter(s => s.classification === "anomaly")
    .map(s => ({
      x: s.lux,
      y: s.score
    }));


  const data = {
    datasets: [
      {
        label: "Normal",
        data: normalPoints,
        backgroundColor: "#35b89a",
        pointRadius: 7
      },
      {
        label: "Anomaly",
        data: anomalyPoints,
        backgroundColor: "#e66a68",
        pointRadius: 8
      }
    ]
  };


  if (anomalyChart) {

    anomalyChart.data = data;
    anomalyChart.update();

    return;
  }


  anomalyChart = new Chart(canvas, {

    type: "scatter",

    data,

    options: {

      responsive: true,

      maintainAspectRatio: false,

      plugins: {
        legend: {
          display: true
        }
      },

      scales: {

        x: {
          title: {
            display: true,
            text: "Ambient light (lux)"
          }
        },

        y: {
          title: {
            display: true,
            text: "Isolation Forest anomaly score"
          }
        }

      }

    }

  });

}


// ==========================================================
// RANDOM FOREST TANK PREDICTION CHART
// ==========================================================

function drawPredictionChart(history, predicted) {

  const canvas = $("prediction-chart");

  if (!canvas || typeof Chart === "undefined") return;


  const labels = history.map((item, index) =>
    "Reading " + (index + 1)
  );

  const actualValues = history.map(item =>
    Number(item.percent)
  );


  const predictedValues = history.map(() => null);


  if (predicted !== null && history.length > 0) {

    labels.push("Next prediction");

    predictedValues[predictedValues.length - 1] =
      actualValues[actualValues.length - 1];

    predictedValues.push(Number(predicted));

    actualValues.push(null);

  }


  const data = {

    labels,

    datasets: [

      {
        label: "Actual tank level",
        data: actualValues,
        borderColor: "#279eaa",
        backgroundColor: "rgba(39,158,170,0.12)",
        tension: 0.3,
        fill: false
      },

      {
        label: "Random Forest prediction",
        data: predictedValues,
        borderColor: "#9575cd",
        backgroundColor: "#9575cd",
        borderDash: [6, 5],
        pointRadius: 6,
        tension: 0.2,
        fill: false,
        spanGaps: true
      }

    ]

  };


  if (predictionChart) {

    predictionChart.data = data;

    predictionChart.update();

    return;
  }


  predictionChart = new Chart(canvas, {

    type: "line",

    data,

    options: {

      responsive: true,

      maintainAspectRatio: false,

      plugins: {
        legend: {
          display: true
        }
      },

      scales: {

        x: {
          title: {
            display: true,
            text: "Sensor readings"
          }
        },

        y: {
          min: 0,
          max: 100,

          title: {
            display: true,
            text: "Tank level (%)"
          }
        }

      }

    }

  });

}


// ==========================================================
// ENERGY ANALYTICS
// ==========================================================

async function loadInsights() {

  try {

    const analytics = await api("/api/analytics");

    $("analytics-kwh").textContent =
      analytics.energy.estimated_daily_kwh + " kWh";

    $("analytics-waste").textContent =
      analytics.energy.potential_waste_kwh + " kWh";

    $("analytics-waste-cost").textContent =
      "₹" + analytics.energy.potential_waste_cost +
      " potential daily cost";


    const maxLoad = Math.max(
      ...currentState.rooms.map(room => room.load_w),
      1
    );


    $("energy-bars").innerHTML =
      currentState.rooms.map(room => `

        <div class="energy-item">

          <span>${room.name}</span>

          <div class="bar-track">

            <div
              class="bar-fill"
              style="width:${room.load_w / maxLoad * 100}%"
            ></div>

          </div>

          <b>${room.load_w} W</b>

        </div>

      `).join("");


    const ai = await api("/api/ai");

    renderML(ai);

  } catch (error) {

    console.error("Analytics error:", error);

  }

}


// ==========================================================
// TOAST MESSAGE
// ==========================================================

function showToast(message) {

  const toast = $("toast");

  toast.textContent = message;

  toast.style.display = "block";

  setTimeout(() => {
    toast.style.display = "none";
  }, 1800);

}


// ==========================================================
// START DASHBOARD
// ==========================================================

refresh(false);

// Update simulated readings every five seconds.
setInterval(() => {
  refresh(true);
}, 5000);
