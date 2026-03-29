# Agent readme: batch simulations and log summaries

This file is aimed at **agents** (and humans) automating repeated `sim_runner` jobs and aggregating results. It complements the main [README.md](README.md).

## Prerequisites

- Repository root as the current working directory.
- Dependencies installed (`py -m pip install -r requirements.txt`).
- On Windows Git Bash / WSL / Linux / macOS, use forward slashes in paths as below; use `py` or `python3` depending on your environment.

## Bash example: 10 games + win counts

```bash
mkdir -p runs/my_batch
for s in $(seq 6000 6009); do
  py simulators/sim_runner.py scenario=max_damage_vs_random_config \
    output=runs/my_batch game.seed="$s"
done
py .cursor/skills/read_logs/scripts/summarize_wins.py runs/my_batch
```

### What this does

1. **`mkdir -p runs/my_batch`** — Ensures an output directory exists for this batch (separate timestamped `sim_*.json` / `sim_*.log` pairs per run).

2. **`for s in $(seq 6000 6009); do ... done`** — Runs the loop with `s` = 6000, 6001, …, 6009 (10 seeds). On macOS or shells without `seq`, you can use `for s in {6000..6009}; do` instead.

3. **`py simulators/sim_runner.py ...`** — [Hydra](https://hydra.cc/docs/intro/) composes `simulators/conf/config.yaml` with `scenario=max_damage_vs_random_config`. **`output=runs/my_batch`** writes JSON and log files there. **`game.seed="$s"`** overrides the scenario’s `game.seed` for that invocation (engine shuffle and policy RNG). Each run appends new `sim_<timestamp>.json` and `sim_<timestamp>.log` files under `runs/my_batch`.

4. **`py .cursor/skills/read_logs/scripts/summarize_wins.py runs/my_batch`** — Uses the project skill **read_logs** script to read every `sim_*.log` in that folder, infer the winner per game (empty-deck loss and combat life lines), and print JSON with **`wins_by_player_index`** (player 0 vs 1) plus per-file **`winner`** entries.

No extra Python beyond `sim_runner.py` and the skill’s `summarize_wins.py` is required for this workflow.

### Related

- **Skill instructions**: [.cursor/skills/read_logs/SKILL.md](.cursor/skills/read_logs/SKILL.md)
- **Matchup scenario**: [simulators/conf/scenario/max_damage_vs_random_config.yaml](simulators/conf/scenario/max_damage_vs_random_config.yaml)
- **CLI overrides**: use dotted keys (e.g. `game.seed=42`, `output=runs`); see the main README.

### Optional: Hydra multirun

For a small sweep without a shell loop:

```bash
py simulators/sim_runner.py -m scenario=max_damage_vs_random_config output=runs/my_batch game.seed=6000,6001,6002
```

Adjust `game.seed` and paths as needed; Hydra creates a subfolder per job under its run directory unless you change `hydra.run.dir` in config.
