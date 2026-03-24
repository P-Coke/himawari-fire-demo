from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass
class Scene:
    timestamp: str
    lat: np.ndarray
    lon: np.ndarray
    ba03: np.ndarray
    ba04: np.ndarray
    bt07: np.ndarray
    bt14: np.ndarray
    bt15: np.ndarray
    soz: np.ndarray

