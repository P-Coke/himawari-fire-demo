# NetCDF Service Demo

This demo is now a local monolithic service for Himawari NetCDF files.

- input: local directory containing `*.nc`
- processing: ROI crop, cloud masking, rolling-history background, fire detection
- outputs: one output folder per input file with `fire_list.csv`, `summary.json`, `debug_arrays.npz`
- service state: `output/_service/processed_files.json`, `failed_files.json`, `service.log`

Environment:

```powershell
conda activate fire-detect-demo
```

Single pass:

```powershell
python demo\main.py `
  --input-dir . `
  --output-dir demo\output_service `
  --failed-dir demo\failed `
  --config demo\demo_config.yaml
```

Continuous polling:

```powershell
python demo\main.py `
  --input-dir . `
  --output-dir demo\output_service `
  --failed-dir demo\failed `
  --config demo\demo_config.yaml `
  --loop `
  --poll-seconds 30
```

Notes:

- `demo/history` stores rolling background snapshots as `npz`.
- Failed inputs generate JSON records in `demo/failed` and are skipped unless `service.retry_failed` is enabled.
- `external/himawari_hsd2nc` remains available for future HSD support, but HSD is not part of this service path. Converting HSD requires the full 10 segments for the target band and time.
