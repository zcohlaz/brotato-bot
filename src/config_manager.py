"""Config manager - auto-persisting dict backed by JSON file.

Extracted from ok-script's Config class, without PySide6 dependencies.
"""

import json
import os
import logging

logger = logging.getLogger("ok")


class Config(dict):
    def __init__(self, name, default, folder="configs"):
        self.default = default
        self.config_file = os.path.join(os.getcwd(), folder, f"{name}.json")

        config = self._read_json(self.config_file)
        if config is None:
            self.reset_to_default()
        else:
            super().__init__()
            modified = self._verify_config(config, default)
            if modified:
                self.save_file()

    def save_file(self):
        try:
            os.makedirs(os.path.dirname(self.config_file), exist_ok=True)
            with open(self.config_file, "w", encoding="utf-8") as f:
                json.dump(self, f, indent=4, ensure_ascii=False)
        except Exception as e:
            logger.error("save_file error: %s", e)

    def get_default(self, key):
        return self.default.get(key)

    def reset_to_default(self):
        super().clear()
        self.update(self.default)
        self.save_file()

    def __setitem__(self, key, value):
        if value != self.get(key):
            super().__setitem__(key, value)
            self.save_file()

    def __getitem__(self, key):
        try:
            return super().__getitem__(key)
        except KeyError:
            logger.error("KeyError: %s not found in config", key)
            raise

    def __getattr__(self, key):
        if key.startswith("_") or key in ("default", "config_file"):
            raise AttributeError(key)
        try:
            return self[key]
        except KeyError:
            raise AttributeError(f"Config has no attribute '{key}'")

    def _verify_config(self, current, default_config):
        modified = False
        for key in list(current.keys()):
            if key not in default_config:
                del current[key]
                modified = True
        for key in list(default_config.keys()):
            if key not in current or not isinstance(current[key], type(default_config[key])):
                self[key] = default_config[key]
                modified = True
            else:
                self[key] = current[key]
        return modified

    @staticmethod
    def _read_json(file_path):
        if not os.path.exists(file_path):
            return None
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except json.JSONDecodeError:
            return None
