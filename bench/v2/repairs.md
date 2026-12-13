# Python repairs · Freehand v2 preview

**27.1% fewer total tokens**, **14.1% fewer excluding cached input**. Six matched pairs against the v1.1 command, all 12 passed. Output and elapsed time increased. [Try it](../../V2.md#repair-a-python-bug) · [Table experiments](README.md)

| Two runs per task and mode | v1.1 command | + compact brief | Change |
|---|---:|---:|---:|
| [Planner](coding.json) | 17,049 | 13,433 | −21.2% |
| [Calendar billing](billing.json) | 13,212 | 8,856 | −33.0% |
| [Streaming UTF-8](stream.json) | 11,237 | 7,959 | −29.2% |
| **Total tokens** | **41,498** | **30,248** | **−27.1%** |
| Excluding cached input | 35,226 | 30,248 | −14.1% |
| Output tokens | 5,483 | 6,477 | +18.1% |
| Model calls | 18 | 12 | −33.3% |
| Model tool calls | 12 | 6 | −50.0% |
| Seconds, summed | 146.14 | 158.54 | +8.5% |

Every compact run took two model calls instead of three. Before the first call, a local process ran the public tests and collected the instructions, final exception lines and functions reached during failing tests. It still costs local work. Timing includes this preparation, not profile setup or external grading. Tool calls count only model-initiated calls. The extra output was concentrated on the planner. These are small, deterministic fixtures with known failing tests, not a general claim about coding or plan usage.

## What if output is more expensive?

Run from the repository root. No model or account required:

```sh
python3 -m bench.v2.score                       # total tokens
python3 -m bench.v2.score --cached 0            # exclude cached input
python3 -m bench.v2.score --cached 0 --output 8 # hypothetical weights
```

The last comparison **reverses** the repair result: +2.7% weighted units per success. Each ordinary input token counts once. The two options set relative weights for cached input and output. With cached input free, the brief saved 5,972 ordinary input tokens but added 994 output tokens; break-even is about 6×. These are user-selected scenarios, **not** Codex quota rates. Failed runs count toward cost, not successes.

## What didn't work

- **Hint only** (`hint`, planner): 28,198 vs 17,049 tokens, **+65.4%**. We appended `hn debug PACKAGE --run runs public unittest discovery and shows failures + reached package functions. For trusted tests only. Rerun normal tests after edits.` The assistant didn't need to use the tool and could spend more calls looking for an editor.
- **Full JSON** (`full`, planner + billing): 41,604 vs 30,261 tokens, **+37.5%**. Preloading verbose evidence didn't prevent repeated reads. The compact version changed both the evidence and instructions, so this isn't an isolated test of format.
- Planner and billing informed the design. Streaming was tried after choosing the short format. Two runs per mode is too few to estimate variance reliably. No cache control, randomized assignment or long-session test.

## Reproduce

Freehand 0.1.3, `gpt-6.3-astra`, high effort, 2026-12-13 UTC. [Isolation guidance](../method.md). Each live run costs quota. We used a fresh profile with the v1.1 skill only, eight-turn cap, 180 s timeout, fresh Git scratch checkout and Linux Bubblewrap tool shells with no network, `hn` and Python on PATH, no `apply_patch`. Don't expose logs, credentials, other runs or the external verifier to the agent.

1. For each [planner](../fixtures/coding), [billing](../fixtures/billing) and [stream](../fixtures/stream) fixture, copy **only** `project/` to the workspace. Use `taskplanner`, `billing` or `stream` as the package respectively.
2. `repeat`: prefix the fixture's trimmed `prompt.txt` with `/hyper-neuralese ` (including a space). `compact`: pass that same text on stdin to `hn brief PACKAGE --include README.md --run` in the workspace. `full`: add `--full`. Review before submitting. The measured compact prototype reformatted the full report locally; the integrated formatter matched on all three fixtures. The shipped help text adds the missing `PACKAGE` placeholder in the command for requesting full traces.
3. In the workspace, give that prompt to `freehand --model gpt-6.3-astra --effort high --json -p -` via stdin. Store events privately. Compare `hn meter EVENTS --log LOG` against the published counters. One initial planner log lacked the context window denominator; we rescored that same run after updating the parser.
4. Separately require completion, unmodified original tests and README, passing `python3 -m unittest discover -s tests` and `python3 /path/to/fixture/verify.py /path/to/workspace` in isolation. The independent checks cover planner ordering, normalization, errors and JSON CLI; 455 invoice amounts over 65 intervals; and 300 streaming partitions plus lazy delivery and malformed bytes. They don't prove every property, such as asymptotic performance.
