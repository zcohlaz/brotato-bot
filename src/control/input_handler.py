"""Input handler - sends keyboard inputs to the game."""

import math
import time
import pydirectinput

import config
from src.utils.geometry import Vec2, vec_length


class InputHandler:
    """Manages keyboard input for movement."""

    def __init__(self):
        pydirectinput.FAILSAFE = False
        pydirectinput.PAUSE = 0
        self._pressed_keys: set = set()
        self._last_move_time = 0.0

    def move(self, direction: Vec2):
        """Send movement input based on normalized direction vector."""
        dx, dy = direction
        length = vec_length(direction)
        if length < 0.05:
            self._release_all()
            return

        # Determine which keys to press
        keys_to_press = set()
        threshold = config.DIAGONAL_THRESHOLD

        if dy < -threshold:
            keys_to_press.add(config.MOVE_KEYS["up"])
        if dy > threshold:
            keys_to_press.add(config.MOVE_KEYS["down"])
        if dx < -threshold:
            keys_to_press.add(config.MOVE_KEYS["left"])
        if dx > threshold:
            keys_to_press.add(config.MOVE_KEYS["right"])

        # Release keys that shouldn't be pressed
        for key in self._pressed_keys - keys_to_press:
            pydirectinput.keyUp(key)
        self._pressed_keys -= keys_to_press - keys_to_press

        # Press new keys
        for key in keys_to_press - self._pressed_keys:
            pydirectinput.keyDown(key)
        self._pressed_keys = keys_to_press

    def _release_all(self):
        """Release all currently pressed movement keys."""
        for key in self._pressed_keys:
            pydirectinput.keyUp(key)
        self._pressed_keys.clear()

    def cleanup(self):
        """Release all keys on shutdown."""
        self._release_all()
