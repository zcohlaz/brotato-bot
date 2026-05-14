"""ML-based decision engine (placeholder for future implementation).

Planned approach:
1. Record gameplay data: (screenshot, action) pairs from human play
2. Train a CNN to predict optimal movement direction from screenshots
3. Replace or augment the rule engine with learned policy

Data collection format:
- Input: 160x90 grayscale screenshot (downscaled)
- Output: (dx, dy) normalized movement vector
- Storage: numpy .npz files per session
"""

import numpy as np
from typing import Tuple, List, Optional
import os

from ok.util.logger import Logger

logger = Logger.get_logger("ml")

Vec2 = Tuple[float, float]


class MLEngine:
    """Placeholder ML engine for future development."""

    def __init__(self, model_path: Optional[str] = None):
        self.model = None
        self.model_path = model_path or "models/brotato_policy.npz"
        self._recording = False
        self._record_buffer: List[Tuple[np.ndarray, Vec2]] = []

    def load_model(self) -> bool:
        """Load a trained model. Returns True if successful."""
        # TODO: Implement model loading
        logger.warning("No trained model found, using rule engine")
        return False

    def predict(self, frame_gray: np.ndarray) -> Vec2:
        """Predict movement direction from a grayscale frame."""
        if self.model is None:
            return (0.0, 0.0)
        # TODO: Implement inference
        return (0.0, 0.0)

    def start_recording(self):
        """Start recording gameplay data."""
        self._recording = True
        self._record_buffer.clear()
        logger.info("Recording started, play the game to collect data")

    def stop_recording(self, save_path: Optional[str] = None):
        """Stop recording and optionally save data."""
        self._recording = False
        if save_path and self._record_buffer:
            frames = np.array([r[0] for r in self._record_buffer])
            actions = np.array([r[1] for r in self._record_buffer])
            np.savez_compressed(save_path, frames=frames, actions=actions)
            logger.info(f"Saved {len(self._record_buffer)} samples to {save_path}")
        self._record_buffer.clear()

    def record_frame(self, frame_gray: np.ndarray, action: Vec2):
        """Record a single frame-action pair."""
        if not self._recording:
            return
        # Downscale for storage efficiency
        import cv2
        small = cv2.resize(frame_gray, (160, 90))
        self._record_buffer.append((small, action))
