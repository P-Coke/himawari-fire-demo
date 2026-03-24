from __future__ import annotations

from pathlib import Path

import numpy as np

from .models import Scene


def save_history(history_dir: Path, scene: Scene, valid_mask: np.ndarray, result: dict[str, np.ndarray], delta74: np.ndarray) -> Path:
    history_dir.mkdir(parents=True, exist_ok=True)
    safe_ts = scene.timestamp.replace(":", "").replace("-", "").replace(" ", "_")
    out_path = history_dir / f"{safe_ts}.npz"
    np.savez_compressed(
        out_path,
        timestamp=np.array(scene.timestamp),
        bt07=scene.bt07.astype(np.float32),
        delta74=delta74.astype(np.float32),
        valid_mask=valid_mask.astype(np.uint8),
        fire_mask=result["fire_mask"].astype(np.uint8),
    )
    return out_path


def cleanup_history(history_dir: Path, max_frames: int) -> list[Path]:
    history_dir.mkdir(parents=True, exist_ok=True)
    files = sorted(history_dir.glob("*.npz"))
    if len(files) <= max_frames:
        return []
    stale = files[: len(files) - max_frames]
    for path in stale:
        path.unlink(missing_ok=True)
    return stale
