import json
from datetime import date
from pathlib import Path


def save_raw_snapshot(raw_dir, name, data):
    out_dir = Path(raw_dir) / name
    out_dir.mkdir(parents=True, exist_ok=True)

    out_path = out_dir / f"{date.today().isoformat()}.json"
    with open(out_path, "w") as f:
        json.dump(data, f)

    return out_path
