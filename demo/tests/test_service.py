from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import xarray as xr

from demo.fire_demo.background import build_background
from demo.fire_demo.cloud_mask import compute_cloud_mask
from demo.fire_demo.config import load_config
from demo.fire_demo.detector import detect_fire
from demo.fire_demo.history import cleanup_history
from demo.fire_demo.reader import load_scene
from demo.fire_demo.service import process_pass
from demo.fire_demo.logging_utils import JsonLogger


def create_dataset(path: Path, include_albedo04: bool = True) -> None:
    lat = np.array([10.0, 9.5, 9.0], dtype=np.float32)
    lon = np.array([100.0, 100.5, 101.0], dtype=np.float32)
    shape = (3, 3)
    data_vars = {
        "albedo_03": (("latitude", "longitude"), np.full(shape, 0.2, dtype=np.float32)),
        "tbb_07": (("latitude", "longitude"), np.full(shape, 290.0, dtype=np.float32)),
        "tbb_14": (("latitude", "longitude"), np.full(shape, 280.0, dtype=np.float32)),
        "tbb_15": (("latitude", "longitude"), np.full(shape, 282.0, dtype=np.float32)),
        "SOZ": (("latitude", "longitude"), np.full(shape, 50.0, dtype=np.float32)),
        "start_time": (("time",), np.array(["2026-03-04T00:00:40"], dtype="datetime64[ns]")),
    }
    if include_albedo04:
        data_vars["albedo_04"] = (("latitude", "longitude"), np.full(shape, 0.2, dtype=np.float32))
    ds = xr.Dataset(data_vars=data_vars, coords={"latitude": lat, "longitude": lon, "time": [0]})
    ds["tbb_07"].values[1, 1] = 320.0
    ds["tbb_14"].values[1, 1] = 290.0
    ds.to_netcdf(path)


def config_for(tmp_path: Path) -> Path:
    cfg_path = tmp_path / "config.yaml"
    cfg_path.write_text(
        "\n".join(
            [
                "roi:",
                "  mode: pixel",
                "  pixel_window: [0, 3, 0, 3]",
                "cloud:",
                "  day_soz_threshold_deg: 85.0",
                "  day_reflectance_high: 0.9",
                "  day_reflectance_mid: 0.7",
                "  cold_cloud_bt15_k: 265.0",
                "  warm_cloud_bt15_k: 285.0",
                "history:",
                f"  dir: {str((tmp_path / 'history')).replace(chr(92), '/')}",
                "  max_frames: 2",
                "algorithm:",
                "  potential:",
                "    zbt07_min: 0.85",
                "    zbt74_min: 1.6",
                "  sustained:",
                "    max_drop_k: 8.0",
                "  classification:",
                "    cloud_edge_pixels: 1",
                "    noise_bt07_excess_k: 20.0",
                "service:",
                "  poll_seconds: 1",
                "  retry_failed: false",
            ]
        ),
        encoding="utf-8",
    )
    return cfg_path


def test_reader_and_detector_pipeline(tmp_path: Path) -> None:
    nc_path = tmp_path / "sample.nc"
    create_dataset(nc_path)
    cfg = load_config(config_for(tmp_path))
    scene = load_scene(nc_path, cfg["roi"])
    cloud_mask, valid_mask = compute_cloud_mask(scene, cfg["cloud"])
    background = build_background(scene, valid_mask, [])
    result = detect_fire(scene, valid_mask, cloud_mask, background, [], cfg["algorithm"])

    assert scene.bt07.shape == (3, 3)
    assert cloud_mask.shape == (3, 3)
    assert valid_mask.all()
    assert result["fire_mask"][1, 1] == 1
    assert result["credibility"][1, 1] in {1, 2, 4}


def test_cleanup_history_keeps_latest(tmp_path: Path) -> None:
    history_dir = tmp_path / "history"
    history_dir.mkdir()
    for idx in range(3):
        np.savez_compressed(history_dir / f"{idx}.npz", value=np.array([idx], dtype=np.int16))
    stale = cleanup_history(history_dir, max_frames=2)
    remaining = sorted(p.name for p in history_dir.glob("*.npz"))
    assert len(stale) == 1
    assert remaining == ["1.npz", "2.npz"]


def test_process_pass_writes_outputs_and_skips_processed(tmp_path: Path) -> None:
    input_dir = tmp_path / "in"
    output_dir = tmp_path / "out"
    failed_dir = tmp_path / "failed"
    input_dir.mkdir()
    nc_path = input_dir / "sample.nc"
    create_dataset(nc_path)
    cfg = load_config(config_for(tmp_path))
    logger = JsonLogger(output_dir / "_service" / "service.log")

    first = process_pass(input_dir, output_dir, Path(cfg["history"]["dir"]), failed_dir, cfg, logger)
    second = process_pass(input_dir, output_dir, Path(cfg["history"]["dir"]), failed_dir, cfg, logger)

    assert first["handled"] == 1
    assert second["handled"] == 0
    service_dir = output_dir / "_service"
    processed = json.loads((service_dir / "processed_files.json").read_text(encoding="utf-8"))
    assert processed["files"]
    summary_files = list(output_dir.glob("*/summary.json"))
    assert len(summary_files) == 1


def test_process_pass_records_failures(tmp_path: Path) -> None:
    input_dir = tmp_path / "in"
    output_dir = tmp_path / "out"
    failed_dir = tmp_path / "failed"
    input_dir.mkdir()
    bad_nc = input_dir / "bad.nc"
    create_dataset(bad_nc, include_albedo04=False)
    cfg = load_config(config_for(tmp_path))
    logger = JsonLogger(output_dir / "_service" / "service.log")

    result = process_pass(input_dir, output_dir, Path(cfg["history"]["dir"]), failed_dir, cfg, logger)

    assert result["handled"] == 0
    failed_records = list(failed_dir.glob("*.json"))
    assert len(failed_records) == 1
    payload = json.loads(failed_records[0].read_text(encoding="utf-8"))
    assert "Missing required variable" in payload["error"]

