from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Task:
    id: str
    deps: tuple[str, ...] = ()
    priority: int = 0
    duration: int = 0

    @classmethod
    def from_mapping(cls, value: dict[str, Any]) -> "Task":
        if "id" not in value:
            raise ValueError("task is missing id")
        task_id = str(value["id"])
        if not task_id:
            raise ValueError("task id is empty")
        deps = tuple(value.get("deps", ()))
        priority = int(value.get("priority", 0))
        duration = int(value.get("duration", 0))
        if duration < 0:
            raise ValueError(f"negative duration for {task_id}")
        return cls(task_id, deps, priority, duration)
