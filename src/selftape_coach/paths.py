"""Where selftape-coach keeps its data: always inside the project folder."""

import os
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]


def data_dir() -> Path:
    return Path(os.environ.get("STC_DATA_DIR") or PROJECT / ".data")
