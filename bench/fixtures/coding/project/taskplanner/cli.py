import argparse
import json

from .loader import load_tasks
from .planner import plan, total_duration


def main() -> int:
    parser = argparse.ArgumentParser(description="Create a deterministic task plan")
    parser.add_argument("path")
    parser.add_argument("--json", action="store_true", dest="as_json")
    args = parser.parse_args()
    tasks = load_tasks(args.path)
    order = plan(tasks)
    if args.as_json:
        print(json.dumps({"order": order, "total_duration": total_duration(tasks)}))
    else:
        print(" ".join(order))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
