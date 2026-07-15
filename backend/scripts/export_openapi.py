"""Export the local FastAPI contract for deterministic TypeScript generation."""

import json
import sys
from pathlib import Path

backend_dir = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(backend_dir))

from app.main import app


if __name__ == "__main__":
    destination = backend_dir / "openapi.json"
    destination.write_text(json.dumps(app.openapi(), indent=2), encoding="utf-8")
    print(destination)
