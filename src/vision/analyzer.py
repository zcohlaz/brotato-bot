"""Scene analyzer - evaluates danger levels and safe movement directions."""

import math
from typing import List, Tuple
import numpy as np

import config
from src.utils.geometry import (
    Vec2, vec_sub, vec_normalize, vec_scale, vec_distance,
    vec_add, vec_perpendicular, vec_length,
)
from src.vision.detector import FrameData, GameObject

# Number of directions to evaluate for movement
NUM_DIRECTIONS = 16
DIRECTION_ANGLES = [2 * math.pi * i / NUM_DIRECTIONS for i in range(NUM_DIRECTIONS)]


class DangerAssessment:
    """Result of scene danger analysis."""
    def __init__(self):
        self.danger_vector: Vec2 = (0.0, 0.0)  # aggregate danger direction
        self.safe_direction: Vec2 = (0.0, 0.0)  # best safe movement direction
        self.safe_directions: List[Tuple[float, float]] = []  # (angle, score) pairs
        self.nearest_enemy_dist: float = float("inf")
        self.nearest_bullet_dist: float = float("inf")
        self.nearest_item_dist: float = float("inf")
        self.nearest_item_dir: Vec2 = (0.0, 0.0)
        self.is_critical: bool = False  # emergency dodge needed
        self.critical_bullet: GameObject = None
        self.enemy_count: int = 0
        self.bullet_count: int = 0


class Analyzer:
    def __init__(self, screen_width: int, screen_height: int):
        self.sw = screen_width
        self.sh = screen_height

    def analyze(self, data: FrameData) -> DangerAssessment:
        """Analyze current frame and return danger assessment."""
        result = DangerAssessment()

        if data.player is None:
            return result

        px, py = data.player.x, data.player.y
        result.enemy_count = len(data.enemies)
        result.bullet_count = len(data.bullets)

        # --- Nearest enemy ---
        for e in data.enemies:
            d = vec_distance((px, py), (e.x, e.y))
            if d < result.nearest_enemy_dist:
                result.nearest_enemy_dist = d

        # --- Nearest bullet and critical check ---
        for b in data.bullets:
            d = vec_distance((px, py), (b.x, b.y))
            if d < result.nearest_bullet_dist:
                result.nearest_bullet_dist = d
            if d < config.DANGER_RADIUS_CRITICAL:
                result.is_critical = True
                result.critical_bullet = b

        # --- Nearest item ---
        for item in data.items:
            d = vec_distance((px, py), (item.x, item.y))
            if d < result.nearest_item_dist:
                result.nearest_item_dist = d
                result.nearest_item_dir = vec_normalize(vec_sub((item.x, item.y), (px, py)))

        # --- Evaluate safety of each direction ---
        best_score = -float("inf")
        best_angle = 0.0

        for angle in DIRECTION_ANGLES:
            score = self._evaluate_direction(px, py, angle, data)
            result.safe_directions.append((angle, score))
            if score > best_score:
                best_score = score
                best_angle = angle

        result.safe_direction = (
            math.cos(best_angle),
            math.sin(best_angle),
        )

        # --- Aggregate danger vector (points AWAY from threats) ---
        danger = (0.0, 0.0)
        for e in data.enemies:
            diff = vec_sub((px, py), (e.x, e.y))
            d = max(vec_length(diff), 1.0)
            strength = config.DANGER_RADIUS_ENEMY / d
            norm = vec_normalize(diff)
            danger = vec_add(danger, vec_scale(norm, strength))

        for b in data.bullets:
            diff = vec_sub((px, py), (b.x, b.y))
            d = max(vec_length(diff), 1.0)
            strength = config.DANGER_RADIUS_BULLET / d
            norm = vec_normalize(diff)
            danger = vec_add(danger, vec_scale(norm, strength * 2))

        result.danger_vector = danger

        return result

    def _evaluate_direction(
        self, px: float, py: float, angle: float, data: FrameData
    ) -> float:
        """Score a movement direction. Higher = safer/better."""
        dx = math.cos(angle)
        dy = math.sin(angle)
        score = 0.0

        # Distance to check along this direction
        check_dist = config.DANGER_RADIUS_ENEMY * 1.5

        # --- Enemy avoidance ---
        for e in data.enemies:
            # Vector from player to enemy
            to_enemy = vec_sub((e.x, e.y), (px, py))
            d = max(vec_length(to_enemy), 1.0)
            # Dot product: positive means moving toward enemy
            dot = dx * to_enemy[0] / d + dy * to_enemy[1] / d
            # Penalize moving toward enemies, reward moving away
            if d < config.DANGER_RADIUS_ENEMY:
                score -= dot * (config.DANGER_RADIUS_ENEMY / d) * config.WEIGHT_ENEMY_ESCAPE
            # Bonus for maintaining ideal distance
            if d < config.SAFE_DISTANCE:
                score -= (config.SAFE_DISTANCE - d) / config.SAFE_DISTANCE * 0.5

        # --- Bullet avoidance ---
        for b in data.bullets:
            to_bullet = vec_sub((b.x, b.y), (px, py))
            d = max(vec_length(to_bullet), 1.0)
            # Account for bullet velocity
            future_x = b.x + b.vx * 3
            future_y = b.y + b.vy * 3
            to_future = vec_sub((future_x, future_y), (px, py))
            d_future = max(vec_length(to_future), 1.0)
            dot = dx * to_future[0] / d_future + dy * to_future[1] / d_future
            if d_future < config.DANGER_RADIUS_BULLET:
                score -= dot * (config.DANGER_RADIUS_BULLET / d_future) * config.WEIGHT_BULLET_ESCAPE

        # --- Item attraction (low weight) ---
        for item in data.items:
            to_item = vec_sub((item.x, item.y), (px, py))
            d = max(vec_length(to_item), 1.0)
            dot = dx * to_item[0] / d + dy * to_item[1] / d
            score += dot * config.WEIGHT_ITEM_ATTRACT * min(1.0, 200.0 / d)

        # --- Wall avoidance ---
        margin = 80
        # Predicted position after moving in this direction
        future_px = px + dx * check_dist * 0.3
        future_py = py + dy * check_dist * 0.3
        if future_px < margin:
            score -= config.WEIGHT_WALL_AVOID * (margin - future_px) / margin
        if future_px > self.sw - margin:
            score -= config.WEIGHT_WALL_AVOID * (future_px - (self.sw - margin)) / margin
        if future_py < margin:
            score -= config.WEIGHT_WALL_AVOID * (margin - future_py) / margin
        if future_py > self.sh - margin:
            score -= config.WEIGHT_WALL_AVOID * (future_py - (self.sh - margin)) / margin

        return score
