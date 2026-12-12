# Task Planner

Small standard-library-only package for planning a batch of tasks with dependencies.

Each task has an `id`, optional `deps`, integer `priority`, and integer `duration`.
The planner returns task IDs in a deterministic topological order. At every step,
choose the ready task with the highest priority, then the shortest duration, then
the lexicographically smallest ID. Every task must appear exactly once.

Task and dependency IDs may be JSON numbers or strings. Treat them as their string
form for matching and in the returned plan.

The planner must raise `ValueError` containing `unknown dependency` when a task
names an ID that is absent. It must raise `ValueError` containing `dependency cycle`
when dependencies cannot be fully ordered.

Run the public tests with:

```text
python -m unittest discover -s tests -v
```

Run the CLI with:

```text
python -m taskplanner.cli tasks.json
python -m taskplanner.cli tasks.json --json
```

The JSON form must be an object with an `order` array and a `total_duration`
integer. Keep the existing public function names and CLI behavior.
