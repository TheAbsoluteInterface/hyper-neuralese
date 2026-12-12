import json
from pathlib import Path
from typing import Any

from .models import Task


def load_tasks(path: str | Path) -> list[Task]:
    """Load a JSON array of task objects."""
    data: Any = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValueError("task file must contain a JSON array")
    return [Task.from_mapping(item) for item in data]
