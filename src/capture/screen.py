"""Screen capture module using mss for high-speed screenshots."""

from typing import Optional
import numpy as np
import mss
import cv2
import win32gui
import win32con

import config
from ok.util.logger import Logger

logger = Logger.get_logger("capture")


class ScreenCapture:
    def __init__(self):
        self.sct = mss.mss()
        self.game_region = None
        self._waiting_logged = False
        self._find_game_window()

    def _find_game_window(self):
        """Find the Brotato game window and set capture region."""
        if config.GAME_REGION:
            self.game_region = {
                "left": config.GAME_REGION[0],
                "top": config.GAME_REGION[1],
                "width": config.GAME_REGION[2],
                "height": config.GAME_REGION[3],
            }
            return

        hwnd = win32gui.FindWindow(None, config.WINDOW_TITLE)
        if hwnd:
            client_rect = win32gui.GetClientRect(hwnd)
            client_left, client_top = win32gui.ClientToScreen(hwnd, (0, 0))
            self.game_region = {
                "left": client_left,
                "top": client_top,
                "width": client_rect[2],
                "height": client_rect[3],
            }
            self._waiting_logged = False
            logger.info(f"Found game window: {self.game_region}")
        else:
            self.game_region = None
            if not self._waiting_logged:
                logger.warning(f"Waiting for game window '{config.WINDOW_TITLE}'...")
                self._waiting_logged = True

    def refresh_window(self):
        """Re-detect game window position."""
        self._find_game_window()

    @property
    def ready(self) -> bool:
        """Whether the game window has been found."""
        return self.game_region is not None

    def grab(self) -> Optional[np.ndarray]:
        """Capture game screen, return BGR numpy array or None if window not found."""
        if self.game_region is None:
            self._find_game_window()
            if self.game_region is None:
                return None
        screenshot = self.sct.grab(self.game_region)
        frame = np.array(screenshot)
        # mss returns BGRA, convert to BGR
        frame = cv2.cvtColor(frame, cv2.COLOR_BGRA2BGR)
        return frame

    def grab_hsv(self) -> Optional[np.ndarray]:
        """Capture game screen, return HSV numpy array or None if window not found."""
        bgr = self.grab()
        if bgr is None:
            return None
        return cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)

    @property
    def width(self) -> int:
        return self.game_region["width"]

    @property
    def height(self) -> int:
        return self.game_region["height"]

    @property
    def center(self) -> tuple:
        return (self.width // 2, self.height // 2)
