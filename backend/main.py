"""
main.py  —  Flask backend for the AI Posture Correction System.

Endpoints
---------
GET  /video_feed       MJPEG annotated webcam stream
GET  /status           JSON snapshot of current posture analysis
POST /set_exercise     {"exercise": "squat"} — change active exercise
POST /reset_session    Reset rep counter and session stats
POST /toggle_voice     Toggle TTS on/off
GET  /health           {"status": "ok"}
"""

import json
import threading
import time
import cv2
import numpy as np
from flask import Flask, Response, jsonify, request
from flask_cors import CORS

from pose_detector    import PoseDetector
from angle_calculator import get_all_angles
from classifier       import classify, ClassificationResult
from recommender      import Recommender
from voice_feedback   import VoiceFeedback

# ─────────────────────────────────────────────────────────────────────────────
app = Flask(__name__)
CORS(app)

# ─────────────────────────────────────────────────────────────────────────────
# Shared state (all writes/reads protected by _state_lock)
# ─────────────────────────────────────────────────────────────────────────────
_state_lock = threading.Lock()

_state = {
    "exercise":        "auto",    # currently selected exercise key
    "angles":          {},
    "score":           0,
    "is_correct":      False,
    "issues":          [],
    "corrections":     [],
    "stage":           "",
    "rep_count":       0,
    "accuracy":        0.0,
    "avg_score":       0.0,
    "recommendations": [],
    "voice_on":        True,
    "visibility":      0.0,
    "fps":             0,
    "person_detected": False,
}

# ─────────────────────────────────────────────────────────────────────────────
# Singletons
# ─────────────────────────────────────────────────────────────────────────────
_frame_lock   = threading.Lock()
_latest_frame = None   # JPEG bytes for MJPEG clients

_detector    = PoseDetector(model_complexity=1)
_recommender = Recommender()
_voice       = VoiceFeedback()

# ─────────────────────────────────────────────────────────────────────────────
# Camera + AI thread
# ─────────────────────────────────────────────────────────────────────────────

def _camera_loop():
    """
    Runs forever in a background daemon thread.
    1. Grabs frame from webcam
    2. Runs MediaPipe pose detection
    3. Calculates joint angles
    4. Classifies posture with STRICT real logic
    5. Updates shared state
    6. Draws annotated frame
    7. Encodes as JPEG for MJPEG stream
    """
    global _latest_frame

    cap = cv2.VideoCapture(0)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH,  1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
    cap.set(cv2.CAP_PROP_FPS, 30)

    fps_counter = 0
    fps_timer   = time.time()
    current_fps = 0

    while True:
        ret, frame = cap.read()
        if not ret:
            time.sleep(0.05)
            continue

        # ── Run pose detection ────────────────────────────────────
        results    = _detector.detect(frame)
        landmarks  = _detector.get_landmarks(results)
        visibility = _detector.get_visibility(results)

        person_detected = landmarks is not None and visibility > 0.45

        if person_detected:
            # Read selected exercise safely
            with _state_lock:
                selected = _state["exercise"]

            # ── REAL angle calculation ────────────────────────────
            angles = get_all_angles(landmarks)

            # ── REAL posture classification ───────────────────────
            result = classify(angles, selected)

            # ── Update recommender + get tips ─────────────────────
            _recommender.update(result)
            stats = _recommender.get_stats()
            recs  = _recommender.get_top_recommendations(result.exercise)

            # ── Voice feedback ────────────────────────────────────
            with _state_lock:
                voice_on = _state["voice_on"]

            if voice_on:
                if result.is_correct:
                    _voice.speak_success()
                elif result.corrections:
                    _voice.speak_correction(result.corrections)

            # ── Write to shared state ─────────────────────────────
            with _state_lock:
                _state.update({
                    "angles":          {k: round(float(v), 1) for k, v in angles.items()},
                    "score":           result.posture_score,
                    "is_correct":      result.is_correct,
                    "issues":          result.issues,
                    "corrections":     result.corrections,
                    "stage":           result.stage,
                    "rep_count":       stats.rep_count,
                    "accuracy":        stats.accuracy,
                    "avg_score":       stats.avg_score,
                    "recommendations": recs,
                    "exercise":        result.exercise,
                    "visibility":      round(float(visibility), 2),
                    "fps":             current_fps,
                    "person_detected": True,
                })

        else:
            # No person in frame
            with _state_lock:
                _state.update({
                    "person_detected": False,
                    "visibility":      round(float(visibility), 2),
                    "score":           0,
                    "is_correct":      False,
                    "issues":          ["No person detected"],
                    "corrections":     ["Step into the camera frame"],
                    "fps":             current_fps,
                    "angles":          {},
                })

        # ── Draw skeleton ─────────────────────────────────────────
        with _state_lock:
            score    = _state["score"]
            is_ok    = _state["is_correct"]
            issues   = list(_state["issues"])
            stage    = _state["stage"]

        _detector.draw_skeleton(frame, results, score)
        _draw_hud(frame, score, is_ok, issues, stage, current_fps)

        # ── Encode JPEG ───────────────────────────────────────────
        _, jpeg = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 82])
        with _frame_lock:
            _latest_frame = jpeg.tobytes()

        # ── FPS ───────────────────────────────────────────────────
        fps_counter += 1
        if time.time() - fps_timer >= 1.0:
            current_fps = fps_counter
            fps_counter = 0
            fps_timer   = time.time()

    cap.release()


def _draw_hud(frame, score: int, is_correct: bool, issues: list,
              stage: str, fps: int):
    """Draw text overlay onto the annotated frame."""
    h, w = frame.shape[:2]

    # ── Top bar background ────────────────────────────────────────
    overlay = frame.copy()
    cv2.rectangle(overlay, (0, 0), (w, 80), (5, 12, 25), -1)
    cv2.addWeighted(overlay, 0.65, frame, 0.35, 0, frame)

    # Score number
    score_color = (0, 220, 80) if is_correct else ((0, 200, 255) if score > 50 else (0, 60, 255))
    cv2.putText(frame, f"SCORE: {score}", (20, 32),
                cv2.FONT_HERSHEY_SIMPLEX, 0.9, score_color, 2, cv2.LINE_AA)

    # Stage
    if stage:
        cv2.putText(frame, f"[ {stage.upper()} ]", (220, 32),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 212, 255), 2, cv2.LINE_AA)

    # FPS top right
    cv2.putText(frame, f"FPS:{fps}", (w - 110, 32),
                cv2.FONT_HERSHEY_SIMPLEX, 0.65, (120, 120, 120), 1, cv2.LINE_AA)

    # ── Bottom status bar ─────────────────────────────────────────
    overlay2 = frame.copy()
    cv2.rectangle(overlay2, (0, h - 65), (w, h), (5, 12, 25), -1)
    cv2.addWeighted(overlay2, 0.65, frame, 0.35, 0, frame)

    if is_correct:
        status_text  = "✓  CORRECT POSTURE  —  Great job!"
        status_color = (0, 220, 80)
    elif issues:
        status_text  = f"⚠  {issues[0]}"
        status_color = (0, 80, 255)
    else:
        status_text  = "Analysing pose…"
        status_color = (180, 180, 180)

    cv2.putText(frame, status_text, (18, h - 22),
                cv2.FONT_HERSHEY_SIMPLEX, 0.72, status_color, 2, cv2.LINE_AA)

    # Second issue line (if more than one)
    if not is_correct and len(issues) > 1:
        cv2.putText(frame, f"   {issues[1]}", (18, h - 48),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.58, (120, 120, 200), 1, cv2.LINE_AA)


# Start the camera thread immediately
_cam_thread = threading.Thread(target=_camera_loop, daemon=True)
_cam_thread.start()
print("[PostureAI] Camera thread started.")

# ─────────────────────────────────────────────────────────────────────────────
# MJPEG generator
# ─────────────────────────────────────────────────────────────────────────────

def _generate_mjpeg():
    while True:
        with _frame_lock:
            frame = _latest_frame
        if frame:
            yield (
                b"--frame\r\n"
                b"Content-Type: image/jpeg\r\n\r\n" + frame + b"\r\n"
            )
        time.sleep(1 / 30)

# ─────────────────────────────────────────────────────────────────────────────
# Routes
# ─────────────────────────────────────────────────────────────────────────────

@app.route("/video_feed")
def video_feed():
    return Response(
        _generate_mjpeg(),
        mimetype="multipart/x-mixed-replace; boundary=frame",
    )


@app.route("/status")
def status():
    with _state_lock:
        return jsonify(dict(_state))


@app.route("/set_exercise", methods=["POST"])
def set_exercise():
    data     = request.get_json(silent=True) or {}
    exercise = data.get("exercise", "auto")
    valid    = {"auto", "squat", "pushup", "bicep_curl",
                "sitting", "standing", "shoulder_press"}
    if exercise not in valid:
        return jsonify({"error": f"Unknown exercise '{exercise}'"}), 400
    with _state_lock:
        _state["exercise"] = exercise
    # Reset recommender when changing exercise to get fresh tips
    _recommender.reset()
    return jsonify({"exercise": exercise, "ok": True})


@app.route("/reset_session", methods=["POST"])
def reset_session():
    _recommender.reset()
    with _state_lock:
        _state["rep_count"] = 0
        _state["accuracy"]  = 0.0
        _state["avg_score"] = 0.0
    return jsonify({"reset": True})


@app.route("/toggle_voice", methods=["POST"])
def toggle_voice():
    with _state_lock:
        _state["voice_on"] = not _state["voice_on"]
        current = _state["voice_on"]
    return jsonify({"voice_on": current})


@app.route("/health")
def health():
    return jsonify({"status": "ok"})


# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 58)
    print("  PostureAI Backend  —  Real AI Posture Correction System")
    print("  Open frontend/index.html in Chrome")
    print("  API running on http://localhost:5000")
    print("=" * 58)
    app.run(host="0.0.0.0", port=5000, threaded=True)