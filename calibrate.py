"""Calibration tool for Brotato Bot.

Helps tune HSV color ranges for detecting enemies, bullets, and items.
Run this while the game is open to see real-time detection results.
"""

import cv2
import numpy as np
import sys

from src.capture.screen import ScreenCapture


def nothing(x):
    pass


def calibrate_color(name: str, default_low=(0, 0, 0), default_high=(179, 255, 255)):
    """Interactive HSV range calibration for a color category."""
    print(f"\n[Calibrate] Calibrating: {name}")
    print("  Adjust trackbars to isolate the target objects.")
    print("  Press 's' to save and print the config values.")
    print("  Press 'q' to skip.\n")

    capture = ScreenCapture()
    window_name = f"Calibrate: {name}"
    cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(window_name, 800, 600)

    cv2.createTrackbar("H Low", window_name, default_low[0], 179, nothing)
    cv2.createTrackbar("S Low", window_name, default_low[1], 255, nothing)
    cv2.createTrackbar("V Low", window_name, default_low[2], 255, nothing)
    cv2.createTrackbar("H High", window_name, default_high[0], 179, nothing)
    cv2.createTrackbar("S High", window_name, default_high[1], 255, nothing)
    cv2.createTrackbar("V High", window_name, default_high[2], 255, nothing)
    cv2.createTrackbar("Min Area", window_name, 50, 2000, nothing)
    cv2.createTrackbar("Max Area", window_name, 5000, 50000, nothing)

    while True:
        frame = capture.grab()
        if frame is None:
            cv2.waitKey(500)
            continue
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

        h_low = cv2.getTrackbarPos("H Low", window_name)
        s_low = cv2.getTrackbarPos("S Low", window_name)
        v_low = cv2.getTrackbarPos("V Low", window_name)
        h_high = cv2.getTrackbarPos("H High", window_name)
        s_high = cv2.getTrackbarPos("S High", window_name)
        v_high = cv2.getTrackbarPos("V High", window_name)
        min_area = cv2.getTrackbarPos("Min Area", window_name)
        max_area = cv2.getTrackbarPos("Max Area", window_name)

        lower = np.array([h_low, s_low, v_low])
        upper = np.array([h_high, s_high, v_high])
        mask = cv2.inRange(hsv, lower, upper)

        # Morphological cleanup
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)

        # Find contours and draw
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        result = frame.copy()
        count = 0
        for contour in contours:
            area = cv2.contourArea(contour)
            if area < min_area or area > max_area:
                continue
            count += 1
            x, y, w, h = cv2.boundingRect(contour)
            cv2.rectangle(result, (x, y), (x + w, y + h), (0, 255, 0), 2)
            cv2.putText(result, f"{int(area)}", (x, y - 5),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 255, 0), 1)

        # Show mask and result side by side
        mask_bgr = cv2.cvtColor(mask, cv2.COLOR_GRAY2BGR)
        display = np.hstack([result, mask_bgr])

        # Add info text
        cv2.putText(display, f"Detected: {count}", (10, 25),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)

        scale = 0.7
        h, w = display.shape[:2]
        display = cv2.resize(display, (int(w * scale), int(h * scale)))
        cv2.imshow(window_name, display)

        key = cv2.waitKey(30) & 0xFF
        if key == ord("s"):
            print(f"  {name} HSV Low:  ({h_low}, {s_low}, {v_low})")
            print(f"  {name} HSV High: ({h_high}, {s_high}, {v_high})")
            print(f"  {name} Min Area: {min_area}")
            print(f"  {name} Max Area: {max_area}")
            cv2.destroyWindow(window_name)
            return (h_low, s_low, v_low), (h_high, s_high, v_high), min_area, max_area
        elif key == ord("q"):
            cv2.destroyWindow(window_name)
            return None

    cv2.destroyWindow(window_name)


def main():
    print("=" * 50)
    print("  Brotato Bot - Color Calibration Tool")
    print("=" * 50)
    print("\nMake sure the game is open and visible.")
    print("You'll calibrate colors for: enemies, bullets, items.\n")

    input("Press Enter to start...")

    categories = [
        ("Enemy", (0, 80, 80), (20, 255, 255)),
        ("Bullet", (20, 100, 150), (40, 255, 255)),
        ("Item", (40, 80, 80), (85, 255, 255)),
    ]

    results = {}
    for name, default_low, default_high in categories:
        result = calibrate_color(name, default_low, default_high)
        if result:
            results[name] = result

    print("\n" + "=" * 50)
    print("  Calibration Results (copy to config.py)")
    print("=" * 50)
    for name, (low, high, min_a, max_a) in results.items():
        prefix = name.upper()
        print(f"\n{prefix}_HSV_LOW = {low}")
        print(f"{prefix}_HSV_HIGH = {high}")
        print(f"{prefix}_MIN_AREA = {min_a}")
        print(f"{prefix}_MAX_AREA = {max_a}")

    print("\nDone! Update config.py with these values.")


if __name__ == "__main__":
    main()
