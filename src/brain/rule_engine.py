"""Rule-based decision engine for Brotato Bot."""

import math
from typing import Tuple

import config
from src.utils.geometry import Vec2, vec_normalize, vec_add, vec_scale, vec_sub, vec_length
from src.vision.detector import FrameData
from src.vision.analyzer import Analyzer, DangerAssessment


class RuleEngine:
    """Decides movement direction based on rules and heuristics."""

    def __init__(self, analyzer: Analyzer):
        self.analyzer = analyzer

    def decide(self, data: FrameData) -> Vec2:
        """Return a normalized movement direction vector (dx, dy)."""
        if data.player is None:
            return (0.0, 0.0)

        px, py = data.player.x, data.player.y
        assessment = self.analyzer.analyze(data)

        # Priority 1: Emergency dodge from imminent bullets
        if assessment.is_critical and assessment.critical_bullet is not None:
            return self._emergency_dodge(px, py, assessment.critical_bullet)

        # Priority 2: Composite movement from all forces
        move = (0.0, 0.0)

        # Escape force from enemies
        enemy_force = self._enemy_escape_force(px, py, data)
        move = vec_add(move, vec_scale(enemy_force, config.WEIGHT_ENEMY_ESCAPE))

        # Escape force from bullets
        bullet_force = self._bullet_escape_force(px, py, data)
        move = vec_add(move, vec_scale(bullet_force, config.WEIGHT_BULLET_ESCAPE))

        # Item attraction (only when safe)
        if assessment.nearest_enemy_dist > config.SAFE_DISTANCE * 0.8:
            item_force = self._item_attraction_force(px, py, data)
            move = vec_add(move, vec_scale(item_force, config.WEIGHT_ITEM_ATTRACT))

        # Wall avoidance
        wall_force = self._wall_force(px, py)
        move = vec_add(move, vec_scale(wall_force, config.WEIGHT_WALL_AVOID))

        # If no significant force, use the analyzer's best safe direction
        if vec_length(move) < 0.1:
            move = assessment.safe_direction

        # Normalize
        move = vec_normalize(move)
        return move

    def _emergency_dodge(self, px: float, py: float, bullet: FrameData) -> Vec2:
        """Dodge perpendicular to incoming bullet direction."""
        # Direction from bullet to player
        to_player = vec_normalize(vec_sub((px, py), (bullet.x, bullet.y)))
        # Perpendicular direction (either side)
        perp = (-to_player[1], to_player[0])
        # Choose the perpendicular direction that moves toward more open space
        # For simplicity, just pick one side consistently
        return perp

    def _enemy_escape_force(self, px: float, py: float, data: FrameData) -> Vec2:
        """Calculate aggregate escape force from all enemies."""
        force = (0.0, 0.0)
        for enemy in data.enemies:
            diff = vec_sub((px, py), (enemy.x, enemy.y))
            d = max(vec_length(diff), 1.0)
            # Force strength inversely proportional to distance
            strength = config.DANGER_RADIUS_ENEMY / d
            direction = vec_normalize(diff)
            force = vec_add(force, vec_scale(direction, strength))
        return force

    def _bullet_escape_force(self, px: float, py: float, data: FrameData) -> Vec2:
        """Calculate aggregate escape force from all bullets."""
        force = (0.0, 0.0)
        for bullet in data.bullets:
            # Use predicted future position
            future_x = bullet.x + bullet.vx * 2
            future_y = bullet.y + bullet.vy * 2
            diff = vec_sub((px, py), (future_x, future_y))
            d = max(vec_length(diff), 1.0)
            strength = config.DANGER_RADIUS_BULLET / d
            direction = vec_normalize(diff)
            force = vec_add(force, vec_scale(direction, strength))
        return force

    def _item_attraction_force(self, px: float, py: float, data: FrameData) -> Vec2:
        """Calculate attraction force toward nearest items."""
        if not data.items:
            return (0.0, 0.0)
        # Find nearest item
        nearest = min(data.items, key=lambda i: vec_distance_fast(px, py, i.x, i.y))
        diff = vec_sub((nearest.x, nearest.y), (px, py))
        d = max(vec_length(diff), 1.0)
        strength = min(1.0, 200.0 / d)
        return vec_scale(vec_normalize(diff), strength)

    def _wall_force(self, px: float, py: float) -> Vec2:
        """Push away from screen edges."""
        force = (0.0, 0.0)
        margin = 80
        if px < margin:
            force = vec_add(force, ((margin - px) / margin, 0))
        if px > self.analyzer.sw - margin:
            force = vec_add(force, (-(px - (self.analyzer.sw - margin)) / margin, 0))
        if py < margin:
            force = vec_add(force, (0, (margin - py) / margin))
        if py > self.analyzer.sh - margin:
            force = vec_add(force, (0, -(py - (self.analyzer.sh - margin)) / margin))
        return force


def vec_distance_fast(x1: float, y1: float, x2: float, y2: float) -> float:
    return math.sqrt((x1 - x2) ** 2 + (y1 - y2) ** 2)
