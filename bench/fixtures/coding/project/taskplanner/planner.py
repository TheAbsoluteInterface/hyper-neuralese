from collections.abc import Iterable

from .models import Task


def plan(tasks: Iterable[Task]) -> list[str]:
    """Return a deterministic dependency-respecting order."""
    items = list(tasks)
    by_id = {task.id: task for task in items}
    if len(by_id) != len(items):
        raise ValueError("duplicate task id")

    indegree = {task.id: 0 for task in items}
    children: dict[str, list[str]] = {task.id: [] for task in items}
    for task in items:
        for dependency in task.deps:
            if dependency not in by_id:
                raise ValueError(f"unknown dependency {dependency!r} for {task.id}")
            indegree[task.id] += 1
            children[dependency].append(task.id)

    ready = [task.id for task in items if indegree[task.id] == 0]
    order: list[str] = []
    while ready:
        ready.sort(key=lambda task_id: (-by_id[task_id].priority, task_id))
        current = ready.pop(0)
        order.append(current)
        for child in children[current]:
            indegree[child] -= 1
            if indegree[child] == 0:
                ready.append(child)

    if len(order) != len(items):
        raise ValueError("dependency cycle")
    return order


def total_duration(tasks: Iterable[Task]) -> int:
    return sum(task.duration for task in tasks)
