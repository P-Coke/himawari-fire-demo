from __future__ import annotations

import numpy as np
from scipy.ndimage import binary_dilation, convolve

from .models import Scene


def detect_fire(
    scene: Scene,
    valid_mask: np.ndarray,
    cloud_mask: np.ndarray,
    background: dict[str, np.ndarray],
    history_frames: list[dict[str, np.ndarray]],
    cfg: dict,
) -> dict[str, np.ndarray]:
    delta74 = background["delta74"]
    mean07 = background["mean07"]
    std07 = background["std07"]
    mean74 = background["mean74"]
    std74 = background["std74"]

    zbt07 = (scene.bt07 - mean07) / std07
    zbt74 = (delta74 - mean74) / std74

    existing = valid_mask & (scene.bt07 > mean07 + 3.0 * std07) & (delta74 > mean74 + 3.5 * std74)
    potential = valid_mask & (zbt07 > cfg["potential"]["zbt07_min"]) & (zbt74 > cfg["potential"]["zbt74_min"])

    sustained = np.zeros_like(existing, dtype=bool)
    if history_frames:
        prev = history_frames[-1]
        prev_fire = prev["fire_mask"].astype(np.uint8) > 0
        prev_bt07 = prev["bt07"].astype(np.float32)
        sustained = (
            valid_mask
            & prev_fire
            & (scene.bt07 > mean07 + 2.0 * std07)
            & ((scene.bt07 - prev_bt07) > (-cfg["sustained"]["max_drop_k"]))
        )

    anomaly = existing | potential | sustained
    cloud_edge = binary_dilation(cloud_mask, iterations=int(cfg["classification"]["cloud_edge_pixels"])) & anomaly
    neighbor_counts = convolve(anomaly.astype(np.int16), np.ones((3, 3), dtype=np.int16), mode="constant", cval=0)
    isolated = anomaly & (neighbor_counts <= 1)
    strong_outlier = anomaly & ((scene.bt07 - mean07) > cfg["classification"]["noise_bt07_excess_k"])

    level = np.full(scene.bt07.shape, 5, dtype=np.uint8)
    level1 = anomaly & ((scene.bt07 - mean07) >= 15.0) & ((delta74 - mean74) >= 15.0)
    level2 = anomaly & (~level1)
    level3 = cloud_edge
    level4 = isolated & strong_outlier

    level[level1] = 1
    level[level2] = 2
    level[level3] = 3
    level[level4] = 4

    if len(history_frames) >= 2:
        prev1 = history_frames[-1]["fire_mask"].astype(np.uint8) == 0
        prev2 = history_frames[-2]["fire_mask"].astype(np.uint8) == 0
        level[valid_mask & (~anomaly) & prev1 & prev2] = 6

    fire_mask = np.where(level <= 4, 1, 0).astype(np.uint8)
    confidence = np.clip(np.maximum(zbt07, 0.0) * 0.35 + np.maximum(zbt74, 0.0) * 0.35, 0.0, 1.0).astype(np.float32)
    confidence[~valid_mask] = 0.0

    return {
        "fire_mask": fire_mask,
        "credibility": level,
        "confidence": confidence,
        "existing_mask": existing.astype(np.uint8),
        "potential_mask": potential.astype(np.uint8),
        "sustained_mask": sustained.astype(np.uint8),
        "zbt07": zbt07.astype(np.float32),
        "zbt74": zbt74.astype(np.float32),
    }

