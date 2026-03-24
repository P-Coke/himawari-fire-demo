from __future__ import annotations

from pathlib import Path
import warnings

import numpy as np

from .models import Scene


def _safe_nanstd(stack: np.ndarray, axis: int) -> np.ndarray:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", category=RuntimeWarning)
        std = np.nanstd(stack, axis=axis)
    std = np.where(std < 1e-3, 1e-3, std)
    return std.astype(np.float32)


def _safe_nanmedian(stack: np.ndarray, axis: int) -> np.ndarray:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", category=RuntimeWarning)
        return np.nanmedian(stack, axis=axis).astype(np.float32)


def load_history(history_dir: Path, max_frames: int) -> list[dict[str, np.ndarray]]:
    files = sorted(history_dir.glob("*.npz"))[-max_frames:]
    frames: list[dict[str, np.ndarray]] = []
    for path in files:
        with np.load(path) as data:
            frames.append({key: data[key] for key in data.files})
    return frames


def build_background(scene: Scene, valid_mask: np.ndarray, history_frames: list[dict[str, np.ndarray]]) -> dict[str, np.ndarray]:
    delta74 = scene.bt07 - scene.bt14
    bt07_valid = np.where(valid_mask, scene.bt07, np.nan)
    delta_valid = np.where(valid_mask, delta74, np.nan)
    mean07_scalar = float(np.nanmedian(bt07_valid))
    std07_scalar = float(np.nanstd(bt07_valid))
    mean74_scalar = float(np.nanmedian(delta_valid))
    std74_scalar = float(np.nanstd(delta_valid))
    fallback_mean07 = np.full(scene.bt07.shape, mean07_scalar, dtype=np.float32)
    fallback_std07 = np.full(scene.bt07.shape, max(std07_scalar, 1e-3), dtype=np.float32)
    fallback_mean74 = np.full(scene.bt07.shape, mean74_scalar, dtype=np.float32)
    fallback_std74 = np.full(scene.bt07.shape, max(std74_scalar, 1e-3), dtype=np.float32)

    if history_frames:
        bt07_stack = []
        delta_stack = []
        for frame in history_frames:
            hist_valid = frame["valid_mask"].astype(bool)
            bt07_arr = frame["bt07"].astype(np.float32)
            delta_arr = frame["delta74"].astype(np.float32)
            bt07_stack.append(np.where(hist_valid, bt07_arr, np.nan))
            delta_stack.append(np.where(hist_valid, delta_arr, np.nan))

        bt07_stack_np = np.stack(bt07_stack, axis=0)
        delta_stack_np = np.stack(delta_stack, axis=0)
        mean07 = _safe_nanmedian(bt07_stack_np, axis=0)
        std07 = _safe_nanstd(bt07_stack_np, axis=0)
        mean74 = _safe_nanmedian(delta_stack_np, axis=0)
        std74 = _safe_nanstd(delta_stack_np, axis=0)
        mean07 = np.where(np.isfinite(mean07), mean07, fallback_mean07)
        std07 = np.where(np.isfinite(std07), std07, fallback_std07)
        mean74 = np.where(np.isfinite(mean74), mean74, fallback_mean74)
        std74 = np.where(np.isfinite(std74), std74, fallback_std74)
        source = "history"
    else:
        mean07 = fallback_mean07
        std07 = fallback_std07
        mean74 = fallback_mean74
        std74 = fallback_std74
        source = "current-frame-fallback"

    return {
        "delta74": delta74.astype(np.float32),
        "mean07": mean07,
        "std07": std07,
        "mean74": mean74,
        "std74": std74,
        "source": source,
    }
