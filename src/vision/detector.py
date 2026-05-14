"""Vision detector - identifies enemies, bullets, items, and player on screen."""

from dataclasses import dataclass, field
from typing import List, Tuple, Optional
import math
import cv2
import numpy as np

import config
from ok.util.logger import Logger
from ok.feature.Box import Box

logger = Logger.get_logger("detector")


@dataclass
class GameObject:
    """Detected game object with center coordinates and velocity."""
    x: float  # center x
    y: float  # center y
    radius: float
    area: float = 0.0
    vx: float = 0.0
    vy: float = 0.0

    def center(self) -> Tuple[int, int]:
        return int(round(self.x)), int(round(self.y))

    def center_distance(self, other: "GameObject") -> float:
        return math.sqrt((self.x - other.x) ** 2 + (self.y - other.y) ** 2)

    def to_box(self) -> Box:
        """Convert to ok-script Box (top-left corner coordinates)."""
        d = int(round(self.radius * 2))
        return Box(int(round(self.x - self.radius)), int(round(self.y - self.radius)), d, d)


@dataclass
class FrameData:
    player: Optional[GameObject] = None
    enemies: List[GameObject] = field(default_factory=list)
    bullets: List[GameObject] = field(default_factory=list)
    items: List[GameObject] = field(default_factory=list)
    frame_bgr: Optional[np.ndarray] = None
    frame_hsv: Optional[np.ndarray] = None


class Detector:
    def __init__(self, screen_width: int, screen_height: int):
        self.sw = screen_width
        self.sh = screen_height
        self.player_template = None
        self._load_template()
        # Previous frame positions for velocity estimation
        self._prev_enemies: List[GameObject] = []
        self._prev_bullets: List[GameObject] = []

    def _load_template(self):
        """Load player template image for matching."""
        try:
            self.player_template = cv2.imread(config.PLAYER_TEMPLATE_PATH, cv2.IMREAD_COLOR)
            if self.player_template is not None:
                logger.info(f"Player template loaded: {self.player_template.shape}")
            else:
                logger.warning(f"Player template not found at {config.PLAYER_TEMPLATE_PATH}")
        except Exception as e:
            logger.error(f"Failed to load template: {e}")

    def detect(self, frame_bgr: np.ndarray) -> FrameData:
        """Run all detection on a single frame."""
        hsv = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2HSV)
        data = FrameData(frame_bgr=frame_bgr, frame_hsv=hsv)

        data.player = self._detect_player(frame_bgr, hsv)
        data.enemies = self._detect_enemies(hsv)
        data.bullets = self._detect_bullets(hsv)
        data.items = self._detect_items(hsv)

        # Estimate velocities
        self._estimate_velocities(data.enemies, self._prev_enemies)
        self._estimate_velocities(data.bullets, self._prev_bullets)

        self._prev_enemies = data.enemies
        self._prev_bullets = data.bullets

        return data

    def _detect_player(self, frame_bgr: np.ndarray, hsv: np.ndarray) -> Optional[GameObject]:
        """Detect player using template matching or fallback to center."""
        if self.player_template is not None:
            result = cv2.matchTemplate(frame_bgr, self.player_template, cv2.TM_CCOEFF_NORMED)
            _, max_val, _, max_loc = cv2.minMaxLoc(result)
            if max_val >= config.PLAYER_MATCH_THRESHOLD:
                th, tw = self.player_template.shape[:2]
                cx = max_loc[0] + tw // 2
                cy = max_loc[1] + th // 2
                return GameObject(x=cx, y=cy, radius=max(tw, th) / 2)

        # Fallback: assume player is near screen center
        # Use a distinctive color check - player is usually a brownish potato color
        center_x, center_y = self.sw // 2, self.sh // 2
        search_r = 100
        roi_x1 = max(0, center_x - search_r)
        roi_y1 = max(0, center_y - search_r)
        roi_x2 = min(self.sw, center_x + search_r)
        roi_y2 = min(self.sh, center_y + search_r)
        roi = hsv[roi_y1:roi_y2, roi_x1:roi_x2]

        # Potato-brown color range (HSV)
        lower = np.array([10, 50, 80])
        upper = np.array([25, 200, 220])
        mask = cv2.inRange(roi, lower, upper)

        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if contours:
            largest = max(contours, key=cv2.contourArea)
            if cv2.contourArea(largest) > 100:
                M = cv2.moments(largest)
                if M["m00"] > 0:
                    cx = int(M["m10"] / M["m00"]) + roi_x1
                    cy = int(M["m01"] / M["m00"]) + roi_y1
                    x, y, w, h = cv2.boundingRect(largest)
                    return GameObject(x=cx, y=cy, radius=max(w, h) / 2)

        # Ultimate fallback: screen center
        return GameObject(x=float(center_x), y=float(center_y), radius=20.0)

    def _detect_enemies(self, hsv: np.ndarray) -> List[GameObject]:
        """Detect enemies by color filtering."""
        # Red enemies (two ranges due to hue wrap)
        mask1 = cv2.inRange(
            hsv,
            np.array(config.ENEMY_HSV_LOW),
            np.array(config.ENEMY_HSV_HIGH),
        )
        mask2 = cv2.inRange(
            hsv,
            np.array(config.ENEMY_HSV_LOW2),
            np.array(config.ENEMY_HSV_HIGH2),
        )
        mask = cv2.bitwise_or(mask1, mask2)

        # Morphological cleanup
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)

        return self._extract_objects(mask, config.ENEMY_MIN_AREA, config.ENEMY_MAX_AREA)

    def _detect_bullets(self, hsv: np.ndarray) -> List[GameObject]:
        """Detect bullets by color filtering."""
        mask = cv2.inRange(
            hsv,
            np.array(config.BULLET_HSV_LOW),
            np.array(config.BULLET_HSV_HIGH),
        )
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2, 2))
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)

        return self._extract_objects(mask, config.BULLET_MIN_AREA, config.BULLET_MAX_AREA)

    def _detect_items(self, hsv: np.ndarray) -> List[GameObject]:
        """Detect item drops (XP gems, etc.) by color filtering."""
        mask = cv2.inRange(
            hsv,
            np.array(config.ITEM_HSV_LOW),
            np.array(config.ITEM_HSV_HIGH),
        )
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)

        return self._extract_objects(mask, config.ITEM_MIN_AREA, config.ITEM_MAX_AREA)

    def _extract_objects(self, mask: np.ndarray, min_area: float, max_area: float) -> List[GameObject]:
        """Extract GameObjects from a binary mask using contour detection."""
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        objects = []
        for contour in contours:
            area = cv2.contourArea(contour)
            if area < min_area or area > max_area:
                continue
            M = cv2.moments(contour)
            if M["m00"] == 0:
                continue
            cx = M["m10"] / M["m00"]
            cy = M["m01"] / M["m00"]
            radius = np.sqrt(area / np.pi)
            objects.append(GameObject(x=cx, y=cy, radius=radius, area=area))
        return objects

    def _estimate_velocities(self, current: List[GameObject], previous: List[GameObject]):
        """Estimate velocities by matching objects between frames."""
        if not previous:
            return
        for obj in current:
            best_dist = 50.0  # max matching distance
            best_match = None
            for prev in previous:
                d = np.sqrt((obj.x - prev.x) ** 2 + (obj.y - prev.y) ** 2)
                if d < best_dist:
                    best_dist = d
                    best_match = prev
            if best_match is not None:
                obj.vx = obj.x - best_match.x
                obj.vy = obj.y - best_match.y
