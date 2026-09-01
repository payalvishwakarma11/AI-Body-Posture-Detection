"""
voice_feedback.py
-----------------
Thread-safe, non-blocking text-to-speech with per-message cooldown.
Uses pyttsx3.  Falls back silently if TTS is unavailable.
"""

import time
import threading
import logging

logger = logging.getLogger(__name__)

try:
    import pyttsx3
    _TTS_AVAILABLE = True
except ImportError:
    _TTS_AVAILABLE = False
    logger.warning("pyttsx3 not installed — voice feedback disabled.")


class VoiceFeedback:
    """
    Manages TTS with:
      • Global cooldown  (default 4 s) — minimum gap between any two messages
      • Per-message cooldown (default 8 s) — same message not repeated too soon
    """

    PRIORITY_MESSAGES = {
        "Correct posture! Great job!",
        "Perfect form! Keep it up!",
    }

    def __init__(self, global_cooldown: float = 4.0, message_cooldown: float = 8.0):
        self._global_cooldown  = global_cooldown
        self._message_cooldown = message_cooldown

        self._last_spoken_time: float = 0.0          # timestamp of last TTS call
        self._last_messages: dict[str, float] = {}   # message → last spoken timestamp

        self._lock   = threading.Lock()
        self._engine = None

        if _TTS_AVAILABLE:
            self._init_engine()

    # ──────────────────────────────────────────────────────────────
    # Private helpers
    # ──────────────────────────────────────────────────────────────

    def _init_engine(self):
        try:
            self._engine = pyttsx3.init()
            self._engine.setProperty("rate",   155)   # words per minute
            self._engine.setProperty("volume", 0.9)
            # Prefer a clear female voice when available
            voices = self._engine.getProperty("voices")
            for v in voices:
                if "female" in v.name.lower() or "zira" in v.id.lower():
                    self._engine.setProperty("voice", v.id)
                    break
        except Exception as exc:
            logger.error("Failed to initialise TTS engine: %s", exc)
            self._engine = None

    def _speak_blocking(self, text: str):
        """Run TTS in a background thread so it never blocks the main loop."""
        if self._engine is None:
            return
        try:
            self._engine.say(text)
            self._engine.runAndWait()
        except Exception as exc:
            logger.debug("TTS error: %s", exc)

    # ──────────────────────────────────────────────────────────────
    # Public API
    # ──────────────────────────────────────────────────────────────

    def speak(self, message: str, priority: bool = False):
        """
        Speak *message* if cooldown conditions are met.

        Parameters
        ----------
        message  : text to speak
        priority : bypass per-message cooldown (but not global cooldown)
        """
        if not _TTS_AVAILABLE or self._engine is None:
            return

        now = time.time()

        with self._lock:
            # Global cooldown check
            if now - self._last_spoken_time < self._global_cooldown:
                return

            # Per-message cooldown check (skip for priority messages)
            if not priority:
                last = self._last_messages.get(message, 0.0)
                if now - last < self._message_cooldown:
                    return

            # Update timestamps
            self._last_spoken_time       = now
            self._last_messages[message] = now

        # Speak in a daemon thread — won't block webcam loop
        t = threading.Thread(target=self._speak_blocking, args=(message,), daemon=True)
        t.start()

    def speak_correction(self, corrections: list[str]):
        """Speak the first correction in the list (most important)."""
        if corrections:
            self.speak(corrections[0])

    def speak_success(self):
        self.speak("Correct posture! Great job!", priority=True)

    def is_available(self) -> bool:
        return _TTS_AVAILABLE and self._engine is not None
