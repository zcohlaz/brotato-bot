"""Brotato Bot - Configuration

All values are auto-persisted to configs/brotato.json.
Edit this file for defaults, or modify the JSON at runtime.
"""

import sys
from src.config_manager import Config

_defaults = {
    # ============ 游戏窗口 ============
    "WINDOW_TITLE": "Brotato",
    "GAME_REGION": None,  # 自动检测，或手动指定 [left, top, width, height]

    # ============ 截屏设置 ============
    "CAPTURE_FPS": 30,
    "FRAME_INTERVAL": 1.0 / 30,

    # ============ 玩家检测 ============
    "PLAYER_TEMPLATE_PATH": "templates/player.png",
    "PLAYER_MATCH_THRESHOLD": 0.7,

    # ============ 敌人检测 (HSV 颜色范围) ============
    "ENEMY_HSV_LOW": [0, 80, 80],
    "ENEMY_HSV_HIGH": [20, 255, 255],
    "ENEMY_HSV_LOW2": [160, 80, 80],
    "ENEMY_HSV_HIGH2": [180, 255, 255],
    "ENEMY_MIN_AREA": 50,
    "ENEMY_MAX_AREA": 5000,

    # ============ 子弹检测 (HSV 颜色范围) ============
    "BULLET_HSV_LOW": [20, 100, 150],
    "BULLET_HSV_HIGH": [40, 255, 255],
    "BULLET_MIN_AREA": 5,
    "BULLET_MAX_AREA": 200,

    # ============ 物品检测 (HSV 颜色范围) ============
    "ITEM_HSV_LOW": [40, 80, 80],
    "ITEM_HSV_HIGH": [85, 255, 255],
    "ITEM_MIN_AREA": 10,
    "ITEM_MAX_AREA": 500,

    # ============ 危险评估 ============
    "DANGER_RADIUS_ENEMY": 150,
    "DANGER_RADIUS_BULLET": 80,
    "DANGER_RADIUS_CRITICAL": 50,
    "SAFE_DISTANCE": 120,

    # ============ 移动控制 ============
    "MOVE_KEYS": {"up": "w", "down": "s", "left": "a", "right": "d"},
    "DIAGONAL_THRESHOLD": 0.3,

    # ============ 规则权重 ============
    "WEIGHT_BULLET_ESCAPE": 5.0,
    "WEIGHT_ENEMY_ESCAPE": 2.0,
    "WEIGHT_ITEM_ATTRACT": 0.5,
    "WEIGHT_WALL_AVOID": 1.0,

    # ============ 全局热键 ============
    "HOTKEY_TOGGLE": "f9",
    "HOTKEY_QUIT": "f10",
    "HOTKEY_DEBUG": "f8",

    # ============ 调试 ============
    "DEBUG_WINDOW": True,
    "DEBUG_WINDOW_SCALE": 0.8,
    "DRAW_ENEMIES": True,
    "DRAW_BULLETS": True,
    "DRAW_ITEMS": True,
    "DRAW_PLAYER": True,
    "DRAW_DANGER_ZONES": True,
    "DRAW_MOVE_DIRECTION": True,
}

# Create Config instance and replace this module in sys.modules
# so that `config.WINDOW_TITLE` uses Config's __getattr__
_config = Config("brotato", _defaults)
sys.modules[__name__] = _config
