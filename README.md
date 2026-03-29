# MtgSimulator (Simplified)

This repository contains a **phase-based**, two-player, turn-based card-game simulator inspired by MTG concepts, intended for running simulations and experimenting with player policies.

- **Game rules (spec)** live in [`GAME_KNOWLEDGE/`](GAME_KNOWLEDGE/README.md) (see [`GAME_KNOWLEDGE/combat.md`](GAME_KNOWLEDGE/combat.md) for combat).
- This README documents the **implementation**: project structure, key invariants, and how to run tests/simulations.

## Project structure

- `engine/`
  - `simplified_engine.py`: phase-based engine, state models, and `to_dict()/from_dict()` serialization.
  - `deck_builders.py`: reusable deck construction helpers used by YAML configs.
- `player_logic/`
  - `basic_player.py`: example policies (`random`, `pass`, `max_damage`) that choose from engine-provided legal actions.
- `simulators/`
  - `sim_runner.py`: CLI entrypoint that loads a YAML config and runs a single simulation.
  - `example_config.yaml`: example configuration you can run immediately.
- `tests/`: pytest suite for core rules, serialization, deck builders, and config parsing.

## Setup

Install dependencies:

```bash
py -m pip install -r requirements.txt
```

## Run a simulation (YAML-driven)

Run the included example config:

```bash
py simulators\sim_runner.py --config simulators\example_config.yaml
```

Output is JSON on stdout. It includes:

- `winner_idx` and `win_reason`
- final life totals
- `final_state`: the full serialized `GameState` dict (JSON-ready)
- `logs`: a simple event log

Write machine-readable JSON and a human-readable log (same timestamp in both filenames) under a directory:

```bash
py simulators\sim_runner.py --config simulators\example_config.yaml --output runs
```

This creates `runs/sim_<timestamp>.json` (no embedded `logs` field) and `runs/sim_<timestamp>.log` (one event per line).

Optional **`--seed <int>`** overrides `game.seed` from the config for that run (engine setup and policy RNG offsets).

For a **bash batch workflow** (10 runs, then aggregate wins with the read_logs skill), see [agent_readme.md](agent_readme.md).

### YAML config format

`simulators/sim_runner.py` expects a config like:

```yaml
game:
  starting_life: 20
  starting_hand_size: 7
  seed: 1

players:
  - policy: random
    deck:
      target_size: 40
      cards:
        - factory: creature_x
          x: 1
          count: 12
      fill_with_lands: true
      land_name: Land

  - policy: max_damage
    deck:
      target_size: 40
      cards:
        - factory: creature_x
          x: 2
          count: 10
      fill_with_lands: true
```

Supported policy names:

- `random`
- `pass`
- `max_damage`

Supported card factories:

- `creature_x` (example creature cost/power/toughness all \(X\))
- `land_basic`
- `sorcery` (placeholder shell; effects are not implemented yet, but it correctly goes to graveyard)

Deck behavior:

- If `fill_with_lands: true`, the deck is padded with lands to `target_size`.
- If `fill_with_lands: false`, the deck must already have exactly `target_size` cards (or omit `target_size`).

## Run tests

```bash
py -m pytest -q
```

## Key implementation invariants (for future work)

- **Phases are explicit**: `untap -> upkeep -> draw -> main1 -> combat -> main2 -> end`.
- **Mana pool resets between phases** for both players.
- **Land play limit**: at most one land per turn across both main phases.
- **Draw from empty deck ends the game** (winner is the opponent).
- **Combat** (see [`GAME_KNOWLEDGE/combat.md`](GAME_KNOWLEDGE/combat.md)): on entering combat, the active player declares attackers (`declare_attackers` with `attacker_ids`); if any attack, the defender declares blockers (`declare_blockers` with `blocks` as `[{ "attacker_id", "blocker_id" }, ...]`). Then damage and destruction resolve simultaneously. **Untapped** creatures only; attackers tap when declared; blocking does not tap blockers. `legal_actions()` only lists minimal templates (e.g. empty declarations); policies may return other payloads validated by `SimplifiedGameEngine.action_is_legal(...)`.
- **`acting_player_idx`**: during `combat` with `game.combat.stage == "blockers"`, the **defender** (non-active player) is the actor for `step()`.
- **Serialization**: `GameState.to_dict()` includes `combat` and `next_permanent_id`; permanents include `permanent_id`.

## Extending the system

Common next steps:

- Add real sorcery effects (and a way to specify them in YAML).
- Summoning sickness, trample, first strike, and other combat extras not yet in the spec.
- Add a more expressive action model (stack/priority, instant-speed, etc.).
- Add more sophisticated policies and/or a learning loop.

