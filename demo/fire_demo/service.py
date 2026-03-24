from __future__ import annotations

import json
import time
from pathlib import Path

from .background import build_background, load_history
from .cloud_mask import compute_cloud_mask
from .detector import detect_fire
from .history import cleanup_history, save_history
from .logging_utils import JsonLogger
from .reader import load_scene
from .writer import output_stem, write_debug_arrays, write_fire_list, write_summary


def _service_dir(output_dir: Path) -> Path:
    return output_dir / "_service"


def _load_json(path: Path, default: dict) -> dict:
    if not path.exists():
        return dict(default)
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def file_signature(path: Path) -> str:
    stat = path.stat()
    return f"{path.resolve()}|{stat.st_size}|{stat.st_mtime_ns}"


def discover_inputs(input_dir: Path) -> list[Path]:
    return sorted(path for path in input_dir.glob("*.nc") if path.is_file())


def process_one(input_path: Path, cfg: dict, output_dir: Path, history_dir: Path, logger: JsonLogger) -> dict:
    scene = load_scene(input_path, cfg["roi"])
    logger.emit(input_path=str(input_path), stage="reader", status="ok", message="scene loaded", event_timestamp=scene.timestamp)

    cloud_mask, valid_mask = compute_cloud_mask(scene, cfg["cloud"])
    logger.emit(input_path=str(input_path), stage="cloud_mask", status="ok", message="cloud mask computed", event_timestamp=scene.timestamp)

    history_frames = load_history(history_dir, int(cfg["history"]["max_frames"]))
    background = build_background(scene, valid_mask, history_frames)
    logger.emit(
        input_path=str(input_path),
        stage="background",
        status="ok",
        message=f"background source={background['source']}",
        event_timestamp=scene.timestamp,
    )

    result = detect_fire(scene, valid_mask, cloud_mask, background, history_frames, cfg["algorithm"])
    logger.emit(input_path=str(input_path), stage="detector", status="ok", message="fire detection complete", event_timestamp=scene.timestamp)

    stem = output_stem(input_path, scene)
    run_dir = output_dir / stem
    fire_list_path = run_dir / "fire_list.csv"
    debug_npz_path = run_dir / "debug_arrays.npz"
    summary_path = run_dir / "summary.json"

    fire_count = write_fire_list(fire_list_path, scene, result)
    write_debug_arrays(debug_npz_path, cloud_mask, valid_mask, result)
    write_summary(summary_path, input_path, scene, background["source"], fire_count)
    save_history(history_dir, scene, valid_mask, result, background["delta74"])
    stale = cleanup_history(history_dir, int(cfg["history"]["max_frames"]))
    logger.emit(
        input_path=str(input_path),
        stage="writer",
        status="ok",
        message=f"outputs written fire_pixels={fire_count} stale_history={len(stale)}",
        event_timestamp=scene.timestamp,
    )
    return {
        "timestamp": scene.timestamp,
        "background_source": background["source"],
        "fire_count": fire_count,
        "run_dir": str(run_dir),
    }


def process_pass(input_dir: Path, output_dir: Path, history_dir: Path, failed_dir: Path, cfg: dict, logger: JsonLogger) -> dict:
    service_dir = _service_dir(output_dir)
    processed_path = service_dir / "processed_files.json"
    failed_path = service_dir / "failed_files.json"

    processed = _load_json(processed_path, {"files": {}})
    failed = _load_json(failed_path, {"files": {}})

    seen = 0
    handled = 0
    for input_path in discover_inputs(input_dir):
        seen += 1
        signature = file_signature(input_path)
        if signature in processed["files"]:
            continue
        if signature in failed["files"] and not cfg["service"]["retry_failed"]:
            continue

        try:
            details = process_one(input_path, cfg, output_dir, history_dir, logger)
            processed["files"][signature] = details
            if signature in failed["files"]:
                failed["files"].pop(signature, None)
            handled += 1
        except Exception as exc:
            failed_dir.mkdir(parents=True, exist_ok=True)
            record = {
                "input": str(input_path),
                "error": str(exc),
                "signature": signature,
            }
            record_path = failed_dir / f"{input_path.stem}.json"
            record_path.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
            failed["files"][signature] = record
            logger.emit(input_path=str(input_path), stage="process", status="error", message=str(exc), event_timestamp=None)

    _write_json(processed_path, processed)
    _write_json(failed_path, failed)
    return {"seen": seen, "handled": handled}


def run_service(
    *,
    input_dir: Path,
    output_dir: Path,
    history_dir: Path,
    failed_dir: Path,
    cfg: dict,
    loop: bool,
    poll_seconds: int,
) -> None:
    logger = JsonLogger(_service_dir(output_dir) / "service.log")
    while True:
        summary = process_pass(input_dir, output_dir, history_dir, failed_dir, cfg, logger)
        logger.emit(
            input_path=str(input_dir),
            stage="service",
            status="ok",
            message=f"pass complete seen={summary['seen']} handled={summary['handled']}",
            event_timestamp=None,
        )
        if not loop:
            return
        time.sleep(poll_seconds)

