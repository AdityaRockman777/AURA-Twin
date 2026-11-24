let currentState = null;
let selectedRoom = "C1";
const $ = (id) => document.getElementById(id);
const fmt = (n, d=1) => Number(n).toFixed(d);

document.querySelectorAll(".nav").forEach(btn => btn.addEventListener("click", () => showPage(btn.dataset.page)));
document.querySelectorAll("[data-goto]").forEach(btn => btn.addEventListener("click", () => showPage(btn.dataset.goto)));

function showPage(page) {
  document.querySelectorAll(".page").forEach(p => p.classList.remove("active"));
  document.querySelectorAll(".nav").forEach(n => n.classList.toggle("active", n.dataset.page === page));
  $("page-" + page).classList.add("active");
  const titles = {overview:"Campus overview",rooms:"Classroom monitoring",water:"Water tank digital twin",insights:"AI insights & analytics"};
  $("page-title").textContent = titles[page];
  if (page === "insights") loadInsights();
  if (page === "rooms" && currentState) renderRoomControls(currentState.rooms);
}

async function api(path, options={}) {
  const response = await fetch(path, {headers:{"Content-Type":"application/json"}, ...options});
  if (!response.ok) throw new Error((await response.json()).detail || "Request failed");
  return response.json();
}
async function refresh(tick=false) {
  try {
    currentState = tick ? await api("/api/tick", {method:"POST"}) : await api("/api/state");
    render(currentState);
    $("clock").textContent = new Date().toLocaleTimeString();
  } catch (e) {
    $("updated").textContent = "Backend not connected";
    console.error(e);
  }
}
function render(s) {
  const rooms = s.rooms, tank = s.tank, energy = s.energy;
  $("updated").textContent = "Updated " + new Date(s.timestamp).toLocaleTimeString();
  $("occupied-count").textContent = rooms.filter(r=>r.occupied).length;
  $("water-main").textContent = fmt(tank.percent,0) + "%";
  $("water-litres").textContent = tank.litres.toLocaleString() + " litres estimated";
  $("energy-main").textContent = fmt(energy.estimated_daily_kwh,1) + " kWh";
  $("energy-cost").textContent = "₹" + fmt(energy.estimated_daily_cost,0) + " estimated daily cost";
  $("alert-count").textContent = s.alerts.length;
  $("alert-chip").textContent = s.alerts.length + " active";
  $("room-overview").innerHTML = rooms.map(r => `<div class="room-row"><div><span class="room-name">${r.name}</span><span class="room-sub">${r.type} · ${r.lights_on?"Lights ON":"Lights OFF"}</span></div><span class="status ${r.occupied?"occupied":"empty"}">${r.occupied?"Occupied":"Empty"}</span><span class="lux">${Math.round(r.lux)} lux</span></div>`).join("");
  $("tank-water").style.height = tank.percent + "%";
  $("tank-percent").textContent = fmt(tank.percent,0) + "%";
  $("tank-litres-side").textContent = tank.litres.toLocaleString() + " L";
  $("tank-depth").textContent = tank.depth_cm + " cm";
  $("tank-distance").textContent = tank.distance_cm + " cm";
  $("alert-list").innerHTML = s.alerts.length ? s.alerts.map(a=>`<div class="alert-row ${a.severity}"><span class="alert-mark"></span><div><b>${a.source} · ${a.severity.toUpperCase()}</b><p>${a.message}</p></div></div>`).join("") : `<div class="empty-note">No active alerts. Current simulated readings are within the configured rules.</div>`;
  $("tank-slider").value = tank.percent;
  $("slider-value").textContent = fmt(tank.percent,0) + "%";
  renderWater(tank);
  if ($("page-rooms").classList.contains("active")) renderRoomControls(rooms);
}
function renderWater(t) {
  $("big-water").style.height = t.percent + "%";
  $("water-big-percent").textContent = fmt(t.percent,1) + "%";
  $("water-big-litres").textContent = t.litres.toLocaleString() + " litres";
  $("water-depth-calc").textContent = t.depth_cm + " cm";
  $("water-distance-calc").textContent = t.distance_cm + " cm";
  $("water-volume-calc").textContent = t.litres.toLocaleString() + " L";
}
function renderRoomControls(rooms) {
  $("room-selector").innerHTML = rooms.map(r=>`<button class="room-choice ${r.id===selectedRoom?"selected":""}" data-room="${r.id}"><b>${r.name}</b><small>${r.type} · ${r.occupied?"Occupied":"Unoccupied"}</small></button>`).join("");
  document.querySelectorAll("[data-room]").forEach(b=>b.addEventListener("click",()=>{selectedRoom=b.dataset.room;renderRoomControls(currentState.rooms)}));
  const r = rooms.find(x=>x.id===selectedRoom);
  if (!r) return;
  $("room-detail").innerHTML = `<div class="detail-title">${r.name}</div><p class="room-sub">${r.type} · Simulated ESP32 sensor node ${r.id}</p>
    <div class="detail-grid"><div class="detail-stat"><span>Occupancy · PIR</span><b>${r.occupied?"YES":"NO"}</b></div><div class="detail-stat"><span>Ambient light · BH1750</span><b>${Math.round(r.lux)} lux</b></div><div class="detail-stat"><span>Lighting state</span><b>${r.lights_on?"ON":"OFF"}</b></div></div>
    <div class="control-row"><label for="occupancy-control">Simulate movement / occupancy</label><input class="toggle" id="occupancy-control" type="checkbox" ${r.occupied?"checked":""}></div>
    <div class="control-row"><label for="lux-control">Ambient light intensity</label><input id="lux-control" type="range" min="0" max="1000" value="${r.lux}"><b id="lux-value">${Math.round(r.lux)} lux</b></div>
    <div class="control-row"><label for="light-control">Virtual room lights</label><input class="toggle" id="light-control" type="checkbox" ${r.lights_on?"checked":""}></div>
    <button class="primary-button" id="save-room">Apply room simulation</button>
    <div class="fine-print">Lighting load assumption: ${r.load_w} W. A warning is raised when the room is unoccupied and virtual lights are ON.</div>`;
  $("lux-control").addEventListener("input",e=>$("lux-value").textContent=e.target.value+" lux");
  $("save-room").addEventListener("click",async()=>{
    try {
      await api("/api/rooms/"+r.id,{method:"POST",body:JSON.stringify({occupied:$("occupancy-control").checked,lux:Number($("lux-control").value),lights_on:$("light-control").checked})});
      await refresh(false);
      showToast("Room simulation updated");
    } catch(e){alert(e.message)}
  });
}
$("tank-slider").addEventListener("input",e=>$("slider-value").textContent=e.target.value+"%");
$("apply-tank").addEventListener("click",async()=>{
  try{await api("/api/tank",{method:"POST",body:JSON.stringify({percent:Number($("tank-slider").value)})});await refresh(false);showToast("Tank level updated");}
  catch(e){alert(e.message)}
});
async function loadInsights(){
  try{
    const [a,ai]=await Promise.all([api("/api/analytics"),api("/api/ai")]);
    $("analytics-kwh").textContent=a.energy.estimated_daily_kwh+" kWh";
    $("analytics-waste").textContent=a.energy.potential_waste_kwh+" kWh";
    $("analytics-waste-cost").textContent="₹"+a.energy.potential_waste_cost+" potential daily cost";
    const max=Math.max(...currentState.rooms.map(r=>r.load_w),1);
    $("energy-bars").innerHTML=currentState.rooms.map(r=>`<div class="energy-item"><span>${r.name}</span><div class="bar-track"><div class="bar-fill" style="width:${r.load_w/max*100}%"></div></div><b>${r.load_w} W</b></div>`).join("");
    const an=ai.anomaly;
    $("anomaly-card").innerHTML=`<div class="ai-symbol">⌁</div><b>${an.status==="flagged"?"Unusual change flagged":an.status==="normal"?"No large anomaly detected":"Collecting readings"}</b><p>${an.message}</p>`;
    $("prediction-card").innerHTML=`<b>${ai.tank_prediction.label}</b><p>${ai.tank_prediction.message}</p><p><strong>Current tank level:</strong> ${ai.tank_prediction.current_percent}%</p><small class="fine-print">${ai.tank_prediction.disclaimer}</small>`;
    const events=a.events;
    $("event-history").innerHTML=events.length?events.map(e=>`<div class="event-row"><time>${new Date(e.timestamp.replace(" ","T")+"Z").toLocaleString()}</time><b>${e.severity.toUpperCase()}</b><p>${e.source}: ${e.message}</p></div>`).join(""):`<div class="empty-note">No events recorded yet. Try making a room empty while its lights are ON, or lower the tank level.</div>`;
  }catch(e){console.error(e)}
}
function showToast(message){
  let t=document.getElementById("toast");
  if(!t){t=document.createElement("div");t.id="toast";t.style.cssText="position:fixed;bottom:22px;right:22px;background:#183d38;border:1px solid #3d8b75;color:#a4f0d0;padding:12px 17px;border-radius:9px;z-index:10;font-size:12px";document.body.appendChild(t)}
  t.textContent=message;t.style.display="block";setTimeout(()=>t.style.display="none",1800);
}
refresh(false);
setInterval(()=>refresh(true),5000);
