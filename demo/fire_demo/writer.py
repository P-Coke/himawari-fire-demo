from __future__ import annotations

import csv
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from .models import Scene


def output_stem(input_path: Path, scene: Scene) -> str:
    safe_ts = scene.timestamp.replace(":", "").replace("-", "").replace(" ", "_")
    return f"{input_path.stem}_{safe_ts}"


def write_fire_list(path: Path, scene: Scene, result: dict[str, np.ndarray]) -> int:
    fire_mask = result["fire_mask"].astype(bool)
    credibility = result["credibility"]
    rows, cols = np.where(fire_mask)

    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["timestamp", "latitude", "longitude", "bt07_value", "delta_bt_74", "credibility_level", "confidence"],
        )
        writer.writeheader()
        for r, c in zip(rows.tolist(), cols.tolist()):
            writer.writerow(
                {
                    "timestamp": scene.timestamp,
                    "latitude": float(scene.lat[r, c]),
                    "longitude": float(scene.lon[r, c]),
                    "bt07_value": float(scene.bt07[r, c]),
                    "delta_bt_74": float(scene.bt07[r, c] - scene.bt14[r, c]),
                    "credibility_level": int(credibility[r, c]),
                    "confidence": float(result["confidence"][r, c]),
                }
            )
    return len(rows)


def write_debug_arrays(path: Path, cloud_mask: np.ndarray, valid_mask: np.ndarray, result: dict[str, np.ndarray]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        path,
        cloud_mask=cloud_mask.astype(np.uint8),
        valid_mask=valid_mask.astype(np.uint8),
        fire_mask=result["fire_mask"],
        credibility=result["credibility"],
        confidence=result["confidence"],
        existing_mask=result["existing_mask"],
        potential_mask=result["potential_mask"],
        sustained_mask=result["sustained_mask"],
        zbt07=result["zbt07"],
        zbt74=result["zbt74"],
    )


def write_summary(path: Path, input_path: Path, scene: Scene, background_source: str, fire_count: int) -> None:
    payload = {
        "input": str(input_path),
        "timestamp": scene.timestamp,
        "background_source": background_source,
        "fire_pixel_count": fire_count,
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

