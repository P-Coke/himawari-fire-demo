from __future__ import annotations

import numpy as np

from .models import Scene


def compute_cloud_mask(scene: Scene, cfg: dict) -> tuple[np.ndarray, np.ndarray]:
    combined_reflectance = scene.ba03 + scene.ba04
    is_day = np.isfinite(scene.soz) & (scene.soz < cfg["day_soz_threshold_deg"])

    day_cloud = (
        (combined_reflectance > cfg["day_reflectance_high"])
        | (scene.bt15 < cfg["cold_cloud_bt15_k"])
        | ((combined_reflectance > cfg["day_reflectance_mid"]) & (scene.bt15 < cfg["warm_cloud_bt15_k"]))
    )
    night_cloud = scene.bt15 < cfg["cold_cloud_bt15_k"]
    cloud_mask = np.where(is_day, day_cloud, night_cloud)

    finite_mask = (
        np.isfinite(scene.ba03)
        & np.isfinite(scene.ba04)
        & np.isfinite(scene.bt07)
        & np.isfinite(scene.bt14)
        & np.isfinite(scene.bt15)
        & np.isfinite(scene.soz)
    )
    valid_mask = finite_mask & (~cloud_mask)
    return cloud_mask, valid_mask

