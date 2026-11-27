"""配置加载与默认值。"""
from __future__ import annotations

from pathlib import Path

import yaml

DEFAULTS = {
    "project": "demo",
    "geometry": {"length": 10.0, "height": 1.0, "thickness": 0.1},
    "mesh": {"size": 0.05},
    "material": {"E": 1000.0, "nu": 0.0},
    "load": {"P": 1.0},
    "outputs": {"dir": "output"},
}


def load_config(path: Path) -> dict:
    """读 YAML 并叠默认值（浅层逐节合并）。"""
    cfg = yaml.safe_load(path.read_text()) or {}
    out = {**DEFAULTS, **cfg}
    for key in ("geometry", "mesh", "material", "load", "outputs"):
        out[key] = {**DEFAULTS.get(key, {}), **cfg.get(key, {})}
    return out
