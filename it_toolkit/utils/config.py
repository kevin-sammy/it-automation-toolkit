"""
config.py
---------
YAML config file loader with graceful fallback to defaults.
"""

import os
from typing import Dict
from it_toolkit.utils.logger import setup_logger

logger = setup_logger("config")


def load_config(config_path: str = "config.yaml") -> Dict:
    """
    Load YAML config file. Returns empty dict if file not found.
    Falls back silently so CLI works without a config file.
    """
    if not os.path.exists(config_path):
        logger.debug(f"No config file found at '{config_path}'. Using CLI args / defaults.")
        return {}

    try:
        import yaml
        with open(config_path, "r") as f:
            config = yaml.safe_load(f) or {}
        logger.debug(f"Config loaded from {config_path}")
        return config
    except ImportError:
        logger.warning("PyYAML not installed. Config file ignored. Run: pip install pyyaml")
        return {}
    except Exception as e:
        logger.error(f"Failed to load config: {e}")
        return {}
