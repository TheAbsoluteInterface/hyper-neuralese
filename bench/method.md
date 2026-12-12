# Replaying the comparison

**Offline:** from the repository root, `python3 bench/score.py` recomputes the table from `bench/results.json`. The snapshot contains counters, not transcripts. The two entries per task are matched trials in chronological order. `hn` means Hyper Neuralese.

**Live runs use your account quota.** Set a limit and check usage before, during and after each run. Use a disposable environment with no private files or unrelated credentials. Freehand can execute commands; inspect generated code before running verifiers and run them inside isolation too.

1. Use Freehand 0.1.3 directly (not a wrapper that changes instructions). In each arm start a fresh profile with the same authentication, no custom instructions or other skills and a 14-turn cap. Use a new working directory containing only a copy of `fixtures/<task>/project/`. Provide writable temporary storage. For `coding`, initialize Git on `main` and commit the starter files. Keep `verify.py`, prompts and previous outputs outside the project.
2. Use the unchanged contents of `fixtures/<task>/prompt.txt` with surrounding whitespace stripped. In the command arm only, install with `python3 install.py freehand` into that profile and prefix the task with `/hyper-neuralese ` (slash, name, one space). Pass the prompt via standard input. Example with absolute paths and an already authenticated disposable profile:

   ```sh
   # Run from the copied project. Set PREFIX to an empty string for plain.
   PREFIX='/hyper-neuralese '
   printf '%s%s' "$PREFIX" "$(cat "$CASE/prompt.txt")" | \
     "$FREEHAND" --model gpt-6.3-astra --effort high --json -p - > "$LOG"
   ```

3. Run coding in order `plain, hn, hn, plain` and investigation in order `hn, plain, plain, hn`. Name the four logs per task `<task>-<plain|hn>-<1|2>.jsonl`, numbering each arm from 1. In the original comparison the two task sequences ran concurrently. Cache availability and latency can differ between runs.
4. Run `python3 -B "$CASE/verify.py" "$PROJECT"` against each finished project. For coding, also ensure the original tests are unchanged and run `python3 -B -m unittest discover -s tests` in the project. Inspect tool history and final responses for instructions not captured by artifact checks. Don't discard bad outputs to improve the numbers.
5. From the repo root run `python3 bench/score.py --collect "$LOG_DIR" > candidate.json`. Review the candidate, replacing `bench/results.json` only for an intentional new snapshot. Never publish raw logs, home directories, authentication files or session state.

The reported total is **input + output** over all model calls, including the command, tool results sent back to the model and context replay. Cached input is a subset of input. The separate **excluding cache** measure subtracts cached input once; it is not a price or a rate-limit formula. Percentage saved is `1 − sum(hn) / sum(plain)` rather than an average of percentages. Savings can be negative. Freehand output tokens cover the whole session, not just final prose.
