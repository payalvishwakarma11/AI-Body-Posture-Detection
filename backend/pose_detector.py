"""
pose_detector.py
----------------
Wraps MediaPipe Pose for clean landmark extraction and skeleton drawing.
"""

import cv2
import mediapipe as mp
import numpy as np

# MediaPipe drawing utilities
mp_pose    = mp.solutions.pose
mp_drawing = mp.solutions.drawing_utils
mp_styles  = mp.solutions.drawing_styles


# Custom skeleton colours
_LANDMARK_STYLE = mp_drawing.DrawingSpec(color=(0, 220, 255), thickness=4, circle_radius=5)
_CONNECTION_STYLE = mp_drawing.DrawingSpec(color=(0, 120, 255), thickness=2)


class PoseDetector:
    """
    Initialises MediaPipe Pose and exposes helper methods for
    landmark extraction and annotated frame rendering.
    """

    def __init__(
        self,
        static_image_mode: bool   = False,
        model_complexity: int     = 1,       # 0=light, 1=full, 2=heavy
        smooth_landmarks: bool    = True,
        min_detection_confidence: float = 0.6,
        min_tracking_confidence:  float = 0.5,
    ):
        self._pose = mp_pose.Pose(
            static_image_mode        = static_image_mode,
            model_complexity         = model_complexity,
            smooth_landmarks         = smooth_landmarks,
            min_detection_confidence = min_detection_confidence,
            min_tracking_confidence  = min_tracking_confidence,
        )

    # ──────────────────────────────────────────────────────────────
    # Public methods
    # ──────────────────────────────────────────────────────────────

    def detect(self, frame: np.ndarray):
        """
        Run pose estimation on a BGR frame.

        Returns
        -------
        results : MediaPipe results object  (or None on failure)
        """
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        rgb.flags.writeable = False
        results = self._pose.process(rgb)
        return results

    def draw_skeleton(self, frame: np.ndarray, results, score: int = -1) -> np.ndarray:
        """
        Draw pose skeleton onto *frame* (in-place) and return it.
        Colours the skeleton green if score ≥ 75, yellow if 50-74, red otherwise.
        """
        if not results or not results.pose_landmarks:
            return frame

        # Choose colour based on posture score
        if score >= 75:
            conn_color = (0, 220, 80)     # green — correct
        elif score >= 50:
            conn_color = (0, 200, 255)    # yellow
        else:
            conn_color = (0, 80, 255)     # red — incorrect

        lm_style   = mp_drawing.DrawingSpec(color=(255, 255, 255), thickness=4, circle_radius=5)
        conn_style  = mp_drawing.DrawingSpec(color=conn_color,     thickness=3)

        mp_drawing.draw_landmarks(
            image                    = frame,
            landmark_list            = results.pose_landmarks,
            connections              = mp_pose.POSE_CONNECTIONS,
            landmark_drawing_spec    = lm_style,
            connection_drawing_spec  = conn_style,
        )
        return frame

    def get_landmarks(self, results):
        """
        Return the list of NormalizedLandmark objects, or None if no pose detected.
        """
        if results and results.pose_landmarks:
            return results.pose_landmarks.landmark
        return None

    def get_visibility(self, results) -> float:
        """
        Return average visibility score (0–1) across all landmarks.
        Values < 0.5 indicate the person is partially out of frame.
        """
        lm = self.get_landmarks(results)
        if lm is None:
            return 0.0
        vis = [l.visibility for l in lm]
        return float(np.mean(vis))

    def close(self):
        self._pose.close()
