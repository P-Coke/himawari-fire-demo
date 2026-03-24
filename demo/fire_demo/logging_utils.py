from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path


class JsonLogger:
    def __init__(self, log_path: Path) -> None:
        self.log_path = log_path
        self.log_path.parent.mkdir(parents=True, exist_ok=True)

    def emit(self, *, input_path: str, stage: str, status: str, message: str, event_timestamp: str | None = None) -> None:
        payload = {
            "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "input": input_path,
            "timestamp": event_timestamp,
            "stage": stage,
            "status": status,
            "message": message,
        }
        line = json.dumps(payload, ensure_ascii=False)
        print(line, flush=True)
        with self.log_path.open("a", encoding="utf-8") as f:
            f.write(line + "\n")

