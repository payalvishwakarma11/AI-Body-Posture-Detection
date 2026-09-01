/**
 * script.js — AI Posture Correction System
 * Polls Flask backend for live posture data and updates the dashboard.
 */

const API            = "http://localhost:5000";
const POLL_MS        = 280;   // ~3-4 polls per second

let voiceOn   = true;
let connected = false;

// ── DOM refs ──────────────────────────────────────────────────────────────────
const $connectionBadge = document.getElementById("connectionBadge");
const $connectionLabel = document.getElementById("connectionLabel");
const $fpsBadge        = document.getElementById("fpsBadge");
const $exerciseBadge   = document.getElementById("exerciseBadge");
const $statusBanner    = document.getElementById("statusBanner");
const $statusIcon      = document.getElementById("statusIcon");
const $statusLabel     = document.getElementById("statusLabel");
const $statusDetail    = document.getElementById("statusDetail");
const $scoreCircle     = document.getElementById("scoreCircle");
const $scoreText       = document.getElementById("scoreText");
const $correctionsPanel= document.getElementById("correctionsPanel");
const $anglesGrid      = document.getElementById("anglesGrid");
const $recList         = document.getElementById("recList");
const $statReps        = document.getElementById("statReps");
const $statAccuracy    = document.getElementById("statAccuracy");
const $statAvgScore    = document.getElementById("statAvgScore");
const $statVisibility  = document.getElementById("statVisibility");
const $statExercise    = document.getElementById("statExercise");

// ── Angle display config ──────────────────────────────────────────────────────
// back_angle & neck_angle: 0=upright (GOOD), larger=bad
// knee/elbow: context-dependent — just show value
const ANGLE_KEYS = [
  { key: "avg_knee",      label: "Knees (avg)"    },
  { key: "avg_elbow",     label: "Elbows (avg)"   },
  { key: "avg_hip",       label: "Hips (avg)"     },
  { key: "back_angle",    label: "Back Tilt"      },
  { key: "neck_angle",    label: "Neck Tilt"      },
  { key: "left_knee",     label: "L Knee"         },
  { key: "right_knee",    label: "R Knee"         },
  { key: "shoulder_tilt", label: "Shoulder Level" },
];

// Build angle cards
ANGLE_KEYS.forEach(({ key, label }) => {
  const card       = document.createElement("div");
  card.className   = "angle-card";
  card.id          = `angle_${key}`;
  card.innerHTML   = `
    <div class="angle-label">${label}</div>
    <div class="angle-value" id="val_${key}">--<span>°</span></div>
    <div class="angle-bar"><div class="angle-bar-fill" id="bar_${key}" style="width:0%"></div></div>
  `;
  $anglesGrid.appendChild(card);
});

// ── Poll backend ──────────────────────────────────────────────────────────────
async function poll() {
  try {
    const res  = await fetch(`${API}/status`, { signal: AbortSignal.timeout(1400) });
    const data = await res.json();
    if (!connected) setConnected(true);
    updateUI(data);
  } catch {
    if (connected) setConnected(false);
  }
}

function setConnected(state) {
  connected = state;
  $connectionBadge.className = "connection-badge" + (state ? "" : " offline");
  $connectionLabel.textContent = state ? "Backend Online" : "Backend Offline";
  if (!state) {
    $statusLabel.textContent  = "BACKEND OFFLINE";
    $statusLabel.className    = "status-label neutral";
    $statusDetail.textContent = "Run: cd backend && python main.py";
    $statusIcon.textContent   = "⚡";
  }
}

// ── Main UI renderer ──────────────────────────────────────────────────────────
function updateUI(d) {
  // ── Score ring ──
  const CIRC   = 138.2;
  const offset = CIRC * (1 - (d.score || 0) / 100);
  $scoreCircle.style.strokeDashoffset = offset;
  $scoreCircle.style.stroke = d.is_correct ? "#00ff88"
                            : (d.score || 0) > 50 ? "#ffb700"
                            : "#ff3355";
  $scoreText.textContent = d.score || 0;

  // ── Status banner ──
  if (!d.person_detected) {
    $statusBanner.className  = "status-banner";
    $statusIcon.textContent  = "👤";
    $statusLabel.textContent = "NO PERSON DETECTED";
    $statusLabel.className   = "status-label neutral";
    $statusDetail.textContent = "Step into the camera frame";
  } else if (d.is_correct) {
    $statusBanner.className  = "status-banner correct";
    $statusIcon.textContent  = "✅";
    $statusLabel.textContent = "CORRECT POSTURE — GREAT JOB!";
    $statusLabel.className   = "status-label correct";
    $statusDetail.textContent = `${(d.exercise||"").replace(/_/g," ").toUpperCase()} · Stage: ${d.stage||"—"}`;
  } else {
    $statusBanner.className  = "status-banner incorrect";
    $statusIcon.textContent  = "⚠️";
    $statusLabel.textContent = "POSTURE NEEDS CORRECTION";
    $statusLabel.className   = "status-label incorrect";
    $statusDetail.textContent = (d.issues && d.issues[0]) || "Checking…";
  }

  // ── Corrections list ──
  $correctionsPanel.innerHTML = "";
  if (!d.corrections || d.corrections.length === 0 || d.is_correct) {
    const ok       = document.createElement("div");
    ok.className   = "no-issues";
    ok.textContent = d.is_correct ? "✓ Posture is correct — keep it up!" : "✓ No issues detected";
    $correctionsPanel.appendChild(ok);
  } else {
    d.corrections.forEach(txt => {
      const item   = document.createElement("div");
      item.className = "correction-item";
      item.innerHTML = `<span class="arrow">▶</span>${txt}`;
      $correctionsPanel.appendChild(item);
    });
  }

  // ── Joint angles ──
  if (d.angles && Object.keys(d.angles).length > 0) {
    ANGLE_KEYS.forEach(({ key }) => {
      const val  = d.angles[key];
      const $val = document.getElementById(`val_${key}`);
      const $bar = document.getElementById(`bar_${key}`);
      const $card= document.getElementById(`angle_${key}`);
      if ($val === null || val === undefined) return;

      $val.innerHTML = `${val}<span>°</span>`;

      // For tilt angles (back_angle, neck_angle, shoulder_tilt):
      //   0 = great, scale bar inversely (higher = more red)
      const isTilt = key.includes("angle") || key.includes("tilt");
      const barPct = isTilt
        ? Math.min(100, (val / 45) * 100)          // 0-45° maps to 0-100%
        : Math.min(100, (val / 180) * 100);         // 0-180° maps to 0-100%

      $bar.style.width = barPct + "%";

      // Colour: tilt angles bad when high, joint angles context-dependent
      $card.className = "angle-card";
      if (isTilt) {
        if (val > 30)      $card.classList.add("danger");
        else if (val > 15) $card.classList.add("warning");
      } else {
        // Generic: flag extremes
        if (val < 40 || val > 170) $card.classList.add("danger");
        else if (val < 70 || val > 160) $card.classList.add("warning");
      }
    });
  } else {
    // Clear angles display when no person
    ANGLE_KEYS.forEach(({ key }) => {
      const $val = document.getElementById(`val_${key}`);
      const $bar = document.getElementById(`bar_${key}`);
      if ($val) $val.innerHTML = `--<span>°</span>`;
      if ($bar) $bar.style.width = "0%";
    });
  }

  // ── Recommendations ──
  if (d.recommendations && d.recommendations.length > 0) {
    $recList.innerHTML = d.recommendations.map((rec, i) =>
      `<div class="rec-item">
         <span class="rec-num">${String(i + 1).padStart(2,"0")}</span>
         <span>${rec}</span>
       </div>`
    ).join("");
  }

  // ── Stats bar ──
  $statReps.textContent       = d.rep_count    ?? 0;
  $statAccuracy.innerHTML     = `${d.accuracy  ?? 0}<span class="stat-unit">%</span>`;
  $statAvgScore.textContent   = d.avg_score    ?? 0;
  $statVisibility.innerHTML   = `${Math.round((d.visibility ?? 0) * 100)}<span class="stat-unit">%</span>`;
  $statExercise.textContent   = (d.exercise    ?? "auto").replace(/_/g," ").toUpperCase();

  // ── FPS / exercise badge ──
  $fpsBadge.textContent     = `${d.fps ?? "--"} FPS`;
  $exerciseBadge.textContent = (d.exercise ?? "AUTO").replace(/_/g," ").toUpperCase();
}

// ── Exercise selection ────────────────────────────────────────────────────────
function selectExercise(btn) {
  document.querySelectorAll(".ex-btn").forEach(b => b.classList.remove("active"));
  btn.classList.add("active");
  const exercise = btn.dataset.ex;
  fetch(`${API}/set_exercise`, {
    method:  "POST",
    headers: { "Content-Type": "application/json" },
    body:    JSON.stringify({ exercise }),
  }).catch(() => {});
}

// ── Voice toggle ──────────────────────────────────────────────────────────────
function toggleVoice() {
  const btn = document.getElementById("voiceBtn");
  fetch(`${API}/toggle_voice`, { method: "POST" })
    .then(r => r.json())
    .then(({ voice_on }) => {
      voiceOn             = voice_on;
      btn.textContent     = voice_on ? "🔊 Voice ON" : "🔇 Voice OFF";
      btn.className       = "voice-btn" + (voice_on ? " active" : "");
    })
    .catch(() => {
      voiceOn             = !voiceOn;
      btn.textContent     = voiceOn ? "🔊 Voice ON" : "🔇 Voice OFF";
      btn.className       = "voice-btn" + (voiceOn ? " active" : "");
    });
}

// ── Session reset ─────────────────────────────────────────────────────────────
function resetSession() {
  fetch(`${API}/reset_session`, { method: "POST" }).catch(() => {});
  $statReps.textContent       = "0";
  $statAccuracy.innerHTML     = `0<span class="stat-unit">%</span>`;
  $statAvgScore.textContent   = "0";
}

// ── Camera error / load ───────────────────────────────────────────────────────
function handleCameraError() {
  document.getElementById("offlineMsg").style.display = "flex";
  document.getElementById("cameraFeed").style.display = "none";
  setConnected(false);
}
function handleCameraLoad() {
  document.getElementById("offlineMsg").style.display = "none";
  document.getElementById("cameraFeed").style.display = "block";
}

// ── Boot ──────────────────────────────────────────────────────────────────────
document.getElementById("voiceBtn").classList.add("active");
poll();
setInterval(poll, POLL_MS);