# Freehand · v2 table results

[Python repair results →](repairs.md)

**36.6% fewer total tokens** in four matched pairs versus the v1.1 command on two grouping tasks. **All 16 runs passed** including the first eight exploratory runs. This is not a result for coding tasks or general traffic. [Try the helper](../../V2.md) · [Counters: ledger](ledger.json) · [Counters: returns](returns.json)

## Follow-up: include the independent check

| Two runs per arm | v1.1 command | v1.1 command + verified operation | Reduction |
|---|---:|---:|---:|
| Ledger tokens | 8,161 | 5,357 | 34.4% |
| Returns tokens | 8,885 | 5,446 | 38.7% |
| **Total tokens** | **17,046** | **10,803** | **36.6%** |
| Output tokens | 2,724 | 489 | 82.0% |
| Model calls | 12 | 10 | 16.7% |
| Tool calls | 8 | 6 | 25.0% |
| Wall seconds, summed | 77.35 | 27.86 | 64.0% |

All four pairs used fewer total tokens (reductions ranged from 15.6% to 55.6%). `repeat` means the fresh v1.1 control. `verified` means the same command with one inline operation hint. The verified operation writes the requested artifact, then reads it back, uses fractions and integer tie-breaking to check every group and compares the original file digest. In two of four runs the assistant needed only a single tool call. No host changes or special cache behavior.

## Exploration: a helper by itself didn't beat the command

| Ledger only, two runs per arm | Total tokens | Output | Calls |
|---|---:|---:|---:|
| Plain Freehand | 9,269 | 1,274 | 6 |
| v1.1 command | 8,245 | 1,297 | 6 |
| v1.1 startup | 9,122 | 1,077 | 6 |
| v1.1 startup + group hint | 8,288 | 829 | 6 |

The basic helper saved 10.6% vs plain and 9.1% vs startup, but used **0.5% more** than the command. Both runs wrote separate verification code. We added independent readback and changed hint delivery from startup to inline for the follow-up. The comparison measures the full change, not an isolated effect of readback. A preflight of the new returns fixture also exposed decimal formatting on integer columns, so we added `--integer` before its live trials. These are development fixtures, **not** untouched holdouts. No failed model attempts were discarded.

## Replay and accounting

- Offline: `python3 -m bench.v2.score` at the repository root checks the saved per-turn totals against final usage. `python3 -m unittest discover -s tests` runs both independent artifact checks on the helper without model calls.
- Live (spends quota): Freehand 0.1.3, `gpt-6.3-astra`, high effort, 2026-12-13. Use [the isolation precautions](../method.md), fresh profiles and a separate scratch project per run. We ran tool shells in Linux Bubblewrap without network access, with writable scratch space and the helper available on PATH in every arm. Use the actual Freehand binary, not a launcher that adds prompts. Eight-call ceiling, 180-second timeout, usage checked between runs. Keep credentials, logs, source snapshots and scoring code outside tool reach.
- Generate with `python3 bench/v2/ledger.py generate PROJECT` or `python3 bench/v2/returns.py generate PROJECT`. Preserve the source bytes elsewhere. The fixture modules contain `TASK` and the exact hints. Plain uses only `TASK`. For `command` and `repeat`, install Freehand with `--skill-only` and prepend `/hyper-neuralese ` to `TASK`. For `verified`, also append a newline and `VERIFIED_HINT` to the prompt. For `startup` and `helper`, use the standard v1.1 installer, no slash command. For `helper` only append `HINT` plus a newline to the profile's AGENTS.md. The basic helper didn't yet have `--verify` or `--integer`; ledger follow-up predated `--integer`.
- Pass the prompt via stdin to `freehand --model gpt-6.3-astra --effort high --json -p -` in each project. Order: ledger `command, plain, startup, helper`, then reverse. Follow-up, each fixture: `repeat, verified, verified, repeat`. Collect counters via `hn meter EVENTS --log HARNESS_LOG`. Time the client from launch to exit, not external scoring. Independently compare input bytes, run the generator with `verify` instead of `generate`, and review the reported path and count. An actual file and unchanged inputs matter, not just a good-looking reply.
- Ledger: 1,536 rows, 67 store keys, signed quantities, half-up cents, JSON. Returns: 918 rows, nine multilingual zone codes, signed ties, half-even cents, CSV. The external oracles use integer arithmetic and check complete artifacts. No cache hits or retries were reported. Total = input + output; excluding cached input gave the same results. Counters include tool syntax and hints. Setup, development and local CPU work aren't model token charges in these tasks. Time is noisy; measured tokens do not predict subscription usage or billing.

We have not tested warm caches, multi-turn edits, unrelated codebases, automatic host routing or quota savings here. Keep v2 opt-in until broader tests support changing defaults.
