# Hyper Neuralese vs. plain Freehand

2026-12-12 · Freehand 0.1.3 · `gpt-6.3-astra` · high effort · fresh profiles · two trials per arm per task

| Measure | Plain | Hyper Neuralese | Reduction |
|:--|--:|--:|--:|
| Planner: total tokens | 55,514 | 17,761 | 68.0% |
| Reconciliation: total tokens | 39,181 | 24,704 | 36.9% |
| **Combined total tokens** | **94,695** | **42,465** | **55.2%** |
| Combined excluding cached input | 48,871 | 32,993 | 32.5% |
| Output tokens | 7,901 | 5,548 | 29.8% |
| Model calls | 24 | 12 | 50.0% |
| Tool calls | 26 | 8 | 69.2% |

The command used fewer tokens in all four pairs, including after subtracting cached input. In the planner case it usually combined reading files and checking the initial state, then edited and tested in a second tool call. The largest savings came from fewer repeated inputs, not from shorter final answers. The inline instruction cost is included.

## Quality gate

- [Planner](fixtures/coding/prompt.txt): all four solutions passed the five public tests and [independent verifier](fixtures/coding/verify.py). The public tests stayed unchanged. Tests ran before and after editing and the command-line interface was exercised.
- [Reconciliation](fixtures/investigation/prompt.txt): all four reports passed [independent checks](fixtures/investigation/verify.py) covering all 10 orders, 14 issues, totals, actions and source-file hashes.

The starting planner is intentionally broken. Run its tests on a solution, not as repository CI. This comparison uses the corrected planner fixture from the earlier experiment. We excluded a pilot with contradictory expectations and repeated both arms after a read-only temporary directory caused retries. Only the complete rerun with writable scratch space is scored.

## Limits

These are four paired observations on two small local tasks, not a general savings guarantee. No measurement of Codex skill mode, subscription quota saved, latency or billing is implied. Plain Freehand may win when there is little to batch. A task involving approvals or ambiguous intermediate results may require additional calls. The sample is too small to estimate typical savings across projects.

[Replay instructions and accounting](method.md) · [Counter snapshot](results.json) · [Scoring script](score.py)
