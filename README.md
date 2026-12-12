# Hyper Neuralese

**Spend fewer tokens getting the answer, not just writing it.** An opt-in Freehand command and Codex skill for tasks that involve reading, changing and verifying files.

```text
/hyper-neuralese Fix the planner’s ordering bug. Run the tests and check JSON output.
```

Example reply:

> Fixed tie-breaking for ready tasks. 5 tests passed. JSON output verified. No API changes.

## Install

From this repository, run the line for your client. Python 3.10+, standard library only. No server, hooks or changes to your default instructions.

```sh
python3 install.py freehand  # /hyper-neuralese <task>
python3 install.py codex     # $hyper-neuralese <task>
```

Use the command at the start of a new prompt. Restart the client if necessary. Freehand inserts the instructions directly, so the model doesn't need a separate turn to open a skill file. The Codex skill requires explicit invocation. Both use [the same source](skills/hyper-neuralese/SKILL.md).

The installer won't replace a different file. To uninstall, remove only the installed command `~/.freehand/commands/hyper-neuralese.md` or the installed skill directory `~/.codex/skills/hyper-neuralese/`. Substitute `FREEHAND_HOME` or `CODEX_HOME` if set. Caveman can stay installed.

## Why it can help

Each model call can send earlier context again. A five-word reply can't recover the tokens spent on six trips through the same log. Hyper Neuralese asks the model to:

1. Read related evidence together when safe.
2. Work and verify locally. Return the failures instead of printing every successful row.
3. Report the change, evidence and remaining uncertainty. Keep exact values, warnings and requested detail.

For example, given 10,000 records, compute the mismatch count locally and send the offending IDs. If you requested the whole table, it should still deliver the table. Keep approval boundaries and separate steps that depend on reviewing earlier results.

**Use plain Freehand for simple questions.** The prompt itself costs tokens. “Neuralese” refers to communicating only what's new against shared context, not access to hidden model states or a special tokenizer. This is a fresh implementation inspired by Caveman's terse replies, not a copy of its source.

## Evidence

**In four paired Freehand trials**, the command used 42,465 total tokens versus 94,695 for plain Freehand (55.2% fewer). Excluding cached input, the reduction was 32.5%. All eight outputs passed independent checks. This is a small two-task sample, not a quota or cost estimate.

See [the paired Freehand benchmark](bench/README.md) for the counts, test cases, limitations and replay instructions. Run these checks offline without a model, API key or network:

```sh
python3 -m unittest discover -s tests -v
python3 bench/score.py
```

[MIT license](LICENSE)
