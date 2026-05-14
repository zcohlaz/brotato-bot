"""Brotato Bot - Main entry point.

Controls:
  F9  - Toggle bot on/off
  F8  - Toggle debug visualization
  F10 - Quit
"""

import sys
import time
import threading
import logging
import os
from datetime import datetime
from logging.handlers import TimedRotatingFileHandler
import cv2
import numpy as np

import config
from ok.util.logger import Logger
from src.capture.screen import ScreenCapture
from src.vision.detector import Detector, FrameData
from src.vision.analyzer import Analyzer
from src.brain.rule_engine import RuleEngine
from src.control.input_handler import InputHandler
from src.utils.geometry import vec_length


def _setup_ok_logger():
    """Configure ok-script logger with console + file handlers (without PySide6)."""
    ok_logger = logging.getLogger("ok")
    ok_logger.setLevel(logging.DEBUG)
    formatter = logging.Formatter("[%(asctime)s] %(name)-10s %(levelname)-7s %(message)s", datefmt="%H:%M:%S")

    console = logging.StreamHandler()
    console.setLevel(logging.INFO)
    console.setFormatter(formatter)
    ok_logger.addHandler(console)

    log_dir = os.path.join(os.getcwd(), "logs")
    os.makedirs(log_dir, exist_ok=True)
    today = datetime.now().strftime("%Y-%m-%d")
    file_handler = TimedRotatingFileHandler(
        os.path.join(log_dir, f"{today}.log"), when="midnight", backupCount=7, encoding="utf-8"
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)
    ok_logger.addHandler(file_handler)


_setup_ok_logger()
logger = Logger.get_logger("main")

# Global state
running = True
bot_active = False
debug_visible = True


def hotkey_listener():
    """Listen for global hotkeys in a background thread."""
    import keyboard
    global running, bot_active, debug_visible

    keyboard.add_hotkey(config.HOTKEY_TOGGLE, lambda: toggle_bot())
    keyboard.add_hotkey(config.HOTKEY_QUIT, lambda: quit_bot())
    keyboard.add_hotkey(config.HOTKEY_DEBUG, lambda: toggle_debug())

    while running:
        time.sleep(0.1)


def toggle_bot():
    global bot_active
    bot_active = not bot_active
    state = "ON" if bot_active else "OFF"
    logger.info(f"Bot {state} ({config.HOTKEY_TOGGLE.upper()})")


def quit_bot():
    global running
    running = False
    logger.info("Quitting...")


def toggle_debug():
    global debug_visible
    debug_visible = not debug_visible


def draw_debug(frame: np.ndarray, data: FrameData, direction, assessment) -> np.ndarray:
    """Draw debug visualization on the frame."""
    debug = frame.copy()

    # Draw enemies (red circles)
    if config.DRAW_ENEMIES:
        for e in data.enemies:
            cv2.circle(debug, (int(e.x), int(e.y)), int(e.radius), (0, 0, 255), 2)
            cv2.putText(debug, "E", (int(e.x) - 5, int(e.y) - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 255), 1)

    # Draw bullets (yellow circles)
    if config.DRAW_BULLETS:
        for b in data.bullets:
            cv2.circle(debug, (int(b.x), int(b.y)), max(int(b.radius), 3), (0, 255, 255), 1)

    # Draw items (green circles)
    if config.DRAW_ITEMS:
        for item in data.items:
            cv2.circle(debug, (int(item.x), int(item.y)), int(item.radius), (0, 255, 0), 2)

    # Draw player (blue circle)
    if config.DRAW_PLAYER and data.player:
        cv2.circle(debug, (int(data.player.x), int(data.player.y)),
                    int(data.player.radius), (255, 100, 0), 2)
        cv2.putText(debug, "P", (int(data.player.x) - 5, int(data.player.y) - 15),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 100, 0), 2)

    # Draw danger zones
    if config.DRAW_DANGER_ZONES and data.player:
        px, py = int(data.player.x), int(data.player.y)
        cv2.circle(debug, (px, py), config.DANGER_RADIUS_CRITICAL, (0, 0, 200), 1)
        cv2.circle(debug, (px, py), config.DANGER_RADIUS_ENEMY, (0, 100, 200), 1)

    # Draw movement direction arrow
    if config.DRAW_MOVE_DIRECTION and data.player:
        px, py = int(data.player.x), int(data.player.y)
        dx, dy = direction
        arrow_len = 60
        ex = int(px + dx * arrow_len)
        ey = int(py + dy * arrow_len)
        cv2.arrowedLine(debug, (px, py), (ex, ey), (0, 255, 0), 2, tipLength=0.3)

    # Draw status overlay
    status = "ACTIVE" if bot_active else "PAUSED"
    color = (0, 255, 0) if bot_active else (0, 0, 255)
    cv2.putText(debug, f"Bot: {status}", (10, 25),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
    cv2.putText(debug, f"Enemies: {len(data.enemies)}  Bullets: {len(data.bullets)}",
                (10, 50), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)
    cv2.putText(debug, f"Items: {len(data.items)}", (10, 70),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)

    if assessment:
        cv2.putText(debug, f"Nearest enemy: {assessment.nearest_enemy_dist:.0f}px",
                    (10, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)
        if assessment.is_critical:
            cv2.putText(debug, "DODGE!", (10, 115),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)

    return debug


def main():
    global running, bot_active

    print("=" * 50)
    print("  Brotato Bot v1.0")
    print("=" * 50)
    print(f"  {config.HOTKEY_TOGGLE.upper()} - Toggle bot")
    print(f"  {config.HOTKEY_DEBUG.upper()} - Toggle debug window")
    print(f"  {config.HOTKEY_QUIT.upper()} - Quit")
    print("=" * 50)

    # Start hotkey listener
    hk_thread = threading.Thread(target=hotkey_listener, daemon=True)
    hk_thread.start()

    # Initialize modules
    logger.info("Initializing...")
    capture = ScreenCapture()
    input_handler = InputHandler()

    detector = None
    analyzer = None
    rule_engine = None

    if capture.ready:
        detector = Detector(capture.width, capture.height)
        analyzer = Analyzer(capture.width, capture.height)
        rule_engine = RuleEngine(analyzer)
        logger.info(f"Game region: {capture.width}x{capture.height}")
    else:
        logger.warning(f"Waiting for game window '{config.WINDOW_TITLE}'...")
    logger.info(f"Press {config.HOTKEY_TOGGLE.upper()} to start")

    last_time = time.time()
    fps_counter = 0
    fps_display = 0
    fps_timer = time.time()

    try:
        while running:
            current_time = time.time()
            elapsed = current_time - last_time

            if elapsed < config.FRAME_INTERVAL:
                time.sleep(0.001)
                continue

            last_time = current_time

            # Capture frame
            frame = capture.grab()
            if frame is None:
                time.sleep(1.0)
                continue

            # Lazy init: window found after startup
            if detector is None:
                detector = Detector(capture.width, capture.height)
                analyzer = Analyzer(capture.width, capture.height)
                rule_engine = RuleEngine(analyzer)
                logger.info(f"Game region: {capture.width}x{capture.height}")

            # Detect objects
            data = detector.detect(frame)

            # Decide movement
            direction = (0.0, 0.0)
            assessment = None
            if bot_active and data.player:
                direction = rule_engine.decide(data)
                assessment = analyzer.analyze(data)
                input_handler.move(direction)
            elif not bot_active:
                input_handler.move((0.0, 0.0))

            # Debug visualization
            if debug_visible:
                debug_frame = draw_debug(frame, data, direction, assessment)
                scale = config.DEBUG_WINDOW_SCALE
                if scale != 1.0:
                    h, w = debug_frame.shape[:2]
                    debug_frame = cv2.resize(debug_frame, (int(w * scale), int(h * scale)))
                cv2.imshow("Brotato Bot Debug", debug_frame)
                key = cv2.waitKey(1) & 0xFF
                if key == ord("q"):
                    break
            else:
                cv2.waitKey(1)

            # FPS counter
            fps_counter += 1
            if current_time - fps_timer >= 1.0:
                fps_display = fps_counter
                fps_counter = 0
                fps_timer = current_time

    except KeyboardInterrupt:
        logger.info("Interrupted")
    finally:
        logger.info("Cleaning up...")
        input_handler.cleanup()
        cv2.destroyAllWindows()
        logger.info("Done.")


if __name__ == "__main__":
    main()
