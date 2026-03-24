from __future__ import annotations

import argparse
from pathlib import Path

from .config import load_config
from .service import run_service


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Local monolithic NetCDF fire-detect service.")
    parser.add_argument("--config", default="demo/demo_config.yaml", help="YAML config path.")
    parser.add_argument("--input-dir", default=".", help="Directory containing Himawari NetCDF files.")
    parser.add_argument("--output-dir", default="demo/output_service", help="Per-input output root directory.")
    parser.add_argument("--history-dir", default=None, help="History snapshot directory. Defaults to config history.dir.")
    parser.add_argument("--failed-dir", default="demo/failed", help="Failure record directory.")
    parser.add_argument("--loop", action="store_true", help="Continuously poll the input directory.")
    parser.add_argument("--poll-seconds", type=int, default=None, help="Polling interval in seconds when --loop is set.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    cfg = load_config(Path(args.config))
    poll_seconds = int(args.poll_seconds or cfg["service"]["poll_seconds"])
    history_dir = Path(args.history_dir or cfg["history"]["dir"])

    run_service(
        input_dir=Path(args.input_dir),
        output_dir=Path(args.output_dir),
        history_dir=history_dir,
        failed_dir=Path(args.failed_dir),
        cfg=cfg,
        loop=bool(args.loop),
        poll_seconds=poll_seconds,
    )


if __name__ == "__main__":
    main()

