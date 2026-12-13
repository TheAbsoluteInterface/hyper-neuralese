# Hyper Neuralese

**55.2% fewer total tokens and 50% fewer model calls** in four paired trials against plain Freehand. **All 8 outputs passed independent checks.**

**[♥ Donate via GitHub Sponsors](https://github.com/sponsors/TheAbsoluteInterface)** · Help fund new benchmarks, CLI support, and improvements to Hyper Neuralese.

**[Optional v2 preview](V2.md)** vs the v1.1 command on Freehand: [36.6% fewer total tokens on table tasks](bench/v2/README.md) and [27.1% fewer on Python repairs](bench/v2/repairs.md). Repairs used **more output tokens** and took longer overall. These are separate small trials, not additive savings or plan usage. The installer still uses v1.1.

Hyper Neuralese is a short instruction for coding assistants. It groups safe operations, processes large results locally, and reports what changed.

**[Install](#install)** · **[Ask your AI to install it](#ask-your-ai-to-install-it)** · **[Other CLIs](#other-clis)** · **[Turn it off](#turn-it-off)** · **[Benchmark details](bench/README.md)**

## Results

| Freehand benchmark | Plain Freehand | Hyper Neuralese | Reduction |
|:--|--:|--:|--:|
| **Total tokens** | 94,695 | 42,465 | **55.2%** |
| Tokens excluding cached input | 48,871 | 32,993 | **32.5%** |
| Model calls | 24 | 12 | **50.0%** |
| Tool calls | 26 | 8 | **69.2%** |

The `/hyper-neuralese` command used **68.0% fewer total tokens** on the planner bug fix and **36.9% fewer** on order reconciliation. We tested each task twice per mode. [See the trials and limitations →](bench/README.md)

## Install

Requires Python 3.10+ and no Python packages. [Download the ZIP](https://github.com/TheAbsoluteInterface/hyper-neuralese/archive/refs/heads/main.zip) and open a terminal in the extracted folder, or clone it:

```sh
git clone https://github.com/TheAbsoluteInterface/hyper-neuralese.git
cd hyper-neuralese
```

**Run just one line** for your CLI. On Windows, replace `python3` with `py -3` if needed.

| Your CLI | Install default + skill | Named shortcut |
|---|---|---|
| Freehand | `python3 install.py freehand` | `/hyper-neuralese <task>` |
| Codex CLI | `python3 install.py codex` | `$hyper-neuralese <task>` |
| Claude Code | `python3 install.py claude` | `/hyper-neuralese <task>` |
| Gemini CLI | `python3 install.py gemini` | Ask to use the `hyper-neuralese` skill |
| OpenCode | `python3 install.py opencode` | Ask to use the `hyper-neuralese` skill |

**Start a new session.** Just ask your question. No command needed. The default applies across projects for that profile. The shortcut is also available, but invoking it on top of the default can repeat the instruction. Skill discovery depends on your client's version and settings.

```text
You: Fix the planner's ordering bug. Run the tests and check JSON output.
 AI: Fixed tie-breaking for ready tasks. 5 tests passed. JSON output verified.
```

Want the full explanation? Ask for it. The prompt explicitly preserves requested detail, exact values, uncertainty and warnings. It does not change tool permissions, model settings or approval requirements.

### Choose what to install

Replace `freehand` below with any preset above. Previewing and checking status never write files.

```sh
python3 install.py freehand --dry-run       # Preview paths
python3 install.py freehand --status        # Check both components
python3 install.py freehand --skill-only    # Add just the command or skill
python3 install.py freehand --default-only  # Add just the startup instruction
```

The last two options **add** the selected component, leaving the other untouched. Running the same install twice won't duplicate it. Freehand uses a custom command instead of a skill listing so it can insert the prompt directly. For simple questions, skill-only mode may be cheaper than sending instructions on every session.

## Ask your AI to install it

Copy this into your CLI, replacing `freehand` with your preset. The [installer](install.py) is plain Python; no admin rights, API keys or account access are needed.

```text
Install Hyper Neuralese for freehand only, as both the default and a named skill or command.
Clone https://github.com/TheAbsoluteInterface/hyper-neuralese into a fresh directory or use my existing checkout.
Inspect install.py. From that directory run python3 install.py freehand --dry-run.
Check the paths are for the right profile. If paths are unexpected or files conflict, stop and ask me.
Otherwise run python3 install.py freehand and then python3 install.py freehand --status.
Tell me which files changed, how to start a new session, and how to undo it. Don't change other clients.
```

## Other CLIs

**No installer needed:** paste this into your client's persistent instructions or system prompt. If it has neither, paste it at the beginning of a task.

```text
Where safe: one targeted read batch, one work+verify batch. Compute locally; surface exceptions only. Reply with the delta. Preserve requirements, exact values, uncertainty and warnings.
```

If your client loads a UTF-8 Markdown instructions file or supports `SKILL.md` directories, supply either path or both. Replace the example paths with the ones your client actually reads. Don't point `--instructions` at JSON, YAML, TOML or executable files.

```sh
python3 install.py custom --instructions ~/.mycli/RULES.md --skills-dir ~/.mycli/skills --dry-run
```

Remove `--dry-run` to install. The skill goes under `skills/hyper-neuralese/SKILL.md`. For project-only defaults, use `python3 install.py custom --instructions /path/to/project/AGENTS.md` if your client reads that file. This can change a tracked file, so review before committing.

## Turn it off

Run from the checkout, then start a new session. Replace `freehand` with your preset, or repeat your custom paths.

```sh
python3 install.py freehand --remove --default-only  # Keep the shortcut
python3 install.py freehand --remove --skill-only    # Keep the default
python3 install.py freehand --remove                 # Remove both
```

<details>
<summary>Where files go and how to troubleshoot</summary>

| Preset | Startup file | Command or skill, relative to the same folder |
|---|---|---|
| Freehand | `~/.freehand/AGENTS.md` | `commands/hyper-neuralese.md` |
| Codex | `~/.codex/AGENTS.md` | `skills/hyper-neuralese/` including `agents/openai.yaml` |
| Claude Code | `~/.claude/CLAUDE.md` | `skills/hyper-neuralese/` |
| Gemini CLI | `~/.gemini/GEMINI.md` | `skills/hyper-neuralese/` |
| OpenCode | `~/.config/opencode/AGENTS.md` | `skills/hyper-neuralese/` |

- Respects `FREEHAND_HOME`, `CODEX_HOME`, `CLAUDE_CONFIG_DIR` and `XDG_CONFIG_HOME` for the corresponding presets. Codex uses an existing nonempty `AGENTS.override.md` in preference to `AGENTS.md`.
- The installer appends a marked block, preserves surrounding instructions and rejects edited blocks or conflicting skill files. Uninstall leaves unrelated files alone; empty instruction files and directories may remain. Back up any hand edits before resolving conflicts.
- `--status` checks files, not whether the client loaded them. If defaults disappear, check for a launcher regenerating instructions, a different profile, client context limits, or project rules. Check your client's skill list if the shortcut is missing.
- No need to remove other skills. Avoid enabling multiple contradictory default styles.

</details>

## How it works

Each model call can send earlier context again. Instead of pasting 10,000 rows, compute the mismatch count locally and return the relevant IDs. Keep steps separate if they require review or approval.

This small benchmark measured **Freehand's command**, not startup mode or other clients. It does not predict billing or subscription quota. “Neuralese” means sharing only new information here, not access to hidden model states. Inspired by Caveman's terse replies; independently implemented.

[Benchmark and limitations](bench/README.md) · [Replay instructions](bench/method.md) · [Skill source](skills/hyper-neuralese/SKILL.md) · [MIT license](LICENSE)

```sh
python3 -m unittest discover -s tests -v  # Offline installer and data tests
python3 bench/score.py                    # Recompute published numbers
```
