from __future__ import annotations

from pathlib import Path

import numpy as np
import xarray as xr

from .models import Scene


REQUIRED_VARIABLES = ("albedo_03", "albedo_04", "tbb_07", "tbb_14", "tbb_15", "SOZ")
REQUIRED_COORDS = ("latitude", "longitude")


def _slice_from_config(ds: xr.Dataset, roi_cfg: dict) -> tuple[slice, slice]:
    mode = roi_cfg.get("mode", "pixel")
    if mode == "pixel":
        r0, r1, c0, c1 = roi_cfg["pixel_window"]
        return slice(int(r0), int(r1)), slice(int(c0), int(c1))

    if mode == "bbox":
        min_lon, min_lat, max_lon, max_lat = roi_cfg["bbox"]
        lat = ds["latitude"].values
        lon = ds["longitude"].values
        lat_idx = np.where((lat >= min_lat) & (lat <= max_lat))[0]
        lon_idx = np.where((lon >= min_lon) & (lon <= max_lon))[0]
        if lat_idx.size == 0 or lon_idx.size == 0:
            raise ValueError("Configured bbox has no overlap with the dataset.")
        return slice(int(lat_idx[0]), int(lat_idx[-1]) + 1), slice(int(lon_idx[0]), int(lon_idx[-1]) + 1)

    raise ValueError(f"Unsupported roi.mode: {mode}")


def validate_dataset(ds: xr.Dataset) -> None:
    for coord in REQUIRED_COORDS:
        if coord not in ds:
            raise ValueError(f"Missing required coordinate: {coord}")
    for name in REQUIRED_VARIABLES:
        if name not in ds:
            raise ValueError(f"Missing required variable: {name}")


def load_scene(input_path: Path, roi_cfg: dict) -> Scene:
    ds = xr.open_dataset(input_path, decode_timedelta=False)
    try:
        validate_dataset(ds)
        row_slice, col_slice = _slice_from_config(ds, roi_cfg)
        area = dict(latitude=row_slice, longitude=col_slice)

        lat = np.asarray(ds["latitude"].isel(latitude=row_slice).values, dtype=np.float32)
        lon = np.asarray(ds["longitude"].isel(longitude=col_slice).values, dtype=np.float32)
        lon_grid, lat_grid = np.meshgrid(lon, lat)

        start_time = ds["start_time"].values if "start_time" in ds else None
        if start_time is None or np.asarray(start_time).size == 0:
            timestamp = input_path.stem
        else:
            timestamp = str(np.ravel(start_time)[0])

        return Scene(
            timestamp=timestamp,
            lat=lat_grid,
            lon=lon_grid,
            ba03=np.asarray(ds["albedo_03"].isel(**area).values, dtype=np.float32),
            ba04=np.asarray(ds["albedo_04"].isel(**area).values, dtype=np.float32),
            bt07=np.asarray(ds["tbb_07"].isel(**area).values, dtype=np.float32),
            bt14=np.asarray(ds["tbb_14"].isel(**area).values, dtype=np.float32),
            bt15=np.asarray(ds["tbb_15"].isel(**area).values, dtype=np.float32),
            soz=np.asarray(ds["SOZ"].isel(**area).values, dtype=np.float32),
        )
    finally:
        ds.close()

