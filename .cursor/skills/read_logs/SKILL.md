---
name: read_logs
description: >-
  Project-specific (MtgSimulator): aggregates wins from sim_runner log files in a
  folder via .cursor/skills/read_logs. Counts player 0 vs 1 wins from sim_*.log
  (life and empty-deck). Use in this repo when the user asks to read simulation
  logs, summarize batch runs, or count wins; parameter log_folder is the log
  directory path.
---

# read_logs

## Scope

This is a **project skill**: it lives under this repository’s `.cursor/skills/read_logs/` and targets **this** codebase’s `sim_runner` log format. Do not assume it applies to other projects unless they share the same log lines.

## Parameter

- **`log_folder`**: Path to a directory containing one or more `sim_*.log` files (output from `simulators/sim_runner.py output=<dir>` or equivalent Hydra override).

## What to do

1. Resolve `log_folder` to an absolute path if needed; require that it exists and is a directory.
2. Run the bundled script (preferred):

   ```bash
   python .cursor/skills/read_logs/scripts/summarize_wins.py "<log_folder>"
   ```

   From the repository root, `python` may be `py` on Windows.

3. Present the JSON result to the user in clear form: **`wins_by_player_index`** (entries with `player_index` 0 and 1), **`games_unparseable`**, and per-file **`winner`** in **`files`** if useful.

If you cannot execute the script, replicate its logic exactly (see below).

## Win detection (reusable logic)

Apply in order:

1. **Empty deck** — if any line matches  
   `Player (\d+) tried to draw from empty deck`  
   then that player **lost**; winner is `1 - that_index`.

2. **Life loss to zero or below** — scan **all** matching lines and keep the **last** decisive outcome:
   - **Current combat logs:**  
     `unblocked attackers deal <n> to player (\d+) (life now (-?\d+))`  
     If `life <= 0`, that player **lost**; winner is `1 - that_index`.
   - **Legacy logs** (older auto-combat wording):  
     `creatures deal <n> damage to player (\d+) (life now (-?\d+))`  
     Same rule when `life <= 0`.

If neither rule yields a winner, treat that log file as **unparseable** and report it.

## Output meaning

- **Player index `0`**: first player in the YAML `players` list used for that run.
- **Player index `1`**: second player.
- Map indices to policy names only if the user (or config) supplies them; the skill does not read YAML.

## Files

- Executable summary: [scripts/summarize_wins.py](scripts/summarize_wins.py)
