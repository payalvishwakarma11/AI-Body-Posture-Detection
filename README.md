# 🧠 PostureAI — Real-time AI Posture Correction System

A professional, hackathon-ready AI posture correction system using Python + MediaPipe on the backend and a dark futuristic HTML/CSS/JS dashboard on the frontend.

---

## 📁 Project Structure

```
posture_ai/
│
├── backend/
│   ├── main.py               ← Flask server (run this first)
│   ├── pose_detector.py      ← MediaPipe wrapper
│   ├── angle_calculator.py   ← Joint angle math
│   ├── classifier.py         ← Exercise + posture logic
│   ├── recommender.py        ← Adaptive recommendation engine
│   ├── voice_feedback.py     ← pyttsx3 TTS with cooldown
│   └── requirements.txt
│
├── frontend/
│   ├── index.html            ← Open in browser
│   ├── style.css
│   └── script.js
│
└── README.md
```

---

## ⚙️ Setup & Installation

### Step 1 — Install Python dependencies

```bash
cd backend
pip install -r requirements.txt
```

> Python 3.9+ recommended. On Windows, if `pyttsx3` fails, install `pywin32`:
> ```
> pip install pywin32
> ```

### Step 2 — Start the backend

```bash
python main.py
```

You should see:
```
=======================================================
 AI Posture Correction System — Backend Starting
 Open frontend/index.html in your browser
=======================================================
 * Running on http://0.0.0.0:5000
```

### Step 3 — Open the frontend

Open `frontend/index.html` in **Chrome** or **Edge** (file:// is fine).

The camera stream will appear automatically from `http://localhost:5000/video_feed`.

---

## 🎯 Features

| Feature | Description |
|---|---|
| **Multi-exercise detection** | Squat, Push-up, Bicep Curl, Sitting, Standing, Shoulder Press |
| **Auto-detect mode** | System guesses the exercise from your body position |
| **Joint angle display** | Live angles for knees, elbows, hips, back, neck |
| **Posture score (0–100)** | Real-time score with colour-coded ring |
| **Issue detection** | Specific problem + correction text per frame |
| **Voice feedback** | Spoken corrections via pyttsx3 with smart cooldown |
| **Rep counter** | Auto-counts reps by detecting stage transitions |
| **Session accuracy** | % of frames with correct posture |
| **Adaptive recommendations** | Top-3 tips based on your most common mistakes |
| **MJPEG video stream** | Annotated skeleton shown in browser |
| **Futuristic dark UI** | Neon cyan dashboard with live updates |

---

## 🔌 API Endpoints

| Method | Route | Description |
|---|---|---|
| GET | `/video_feed` | MJPEG annotated camera stream |
| GET | `/status` | JSON snapshot of current posture data |
| POST | `/set_exercise` | `{"exercise": "squat"}` — change mode |
| POST | `/reset_session` | Reset rep counter & stats |
| POST | `/toggle_voice` | Toggle TTS on/off |
| GET | `/health` | `{"status": "ok"}` |

---

## 🧠 Supported Exercises & What Is Checked

### Squat
- Back angle (should be upright)
- Knee angle at bottom (aim for ~90°)
- Hip engagement

### Push-up
- Body plank alignment
- Elbow depth at bottom
- Elbow flare angle

### Bicep Curl
- Shoulder stability (no swinging)
- Torso upright
- Full range of motion

### Sitting Posture
- Back straight (no slouch)
- Head forward (tech neck)
- Shoulder symmetry

### Standing Posture
- Back straight
- Head aligned over shoulders
- Knee lock check

### Shoulder Press
- Lower back arch
- Starting elbow position

---

## 🎨 UI Highlights

- **Dark void background** with subtle grid lines
- **Orbitron** display font for that AI medical look
- **Neon cyan** accents with glow effects
- **Score ring** — animated SVG, green=correct, red=incorrect
- **Scanline** effect on camera feed
- **Live angle cards** with colour-coded bars
- Fully responsive for tablets

---

## 🛠️ Troubleshooting

| Problem | Fix |
|---|---|
| Camera not showing | Make sure `python main.py` is running on port 5000 |
| "No person detected" | Move closer to camera; ensure good lighting |
| Voice not working | Check `pyttsx3` install; try `pip install pyttsx3 pywin32` |
| Low FPS | Set `model_complexity=0` in `pose_detector.py` |
| CORS error in browser | Use Chrome; allow localhost CORS or use `--allow-file-access-from-files` |

---

## 🏆 Built With

- **Python 3.10+**
- **MediaPipe 0.10** — pose landmark detection
- **OpenCV** — camera capture & frame rendering
- **Flask + Flask-CORS** — REST API + MJPEG stream
- **pyttsx3** — offline text-to-speech
- **NumPy** — angle mathematics
- **HTML / CSS / JavaScript** — no framework, pure frontend

---

*Good luck at your hackathon / presentation! 🎉*
