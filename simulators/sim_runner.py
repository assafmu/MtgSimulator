from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from typing import Any, Dict, List, Optional, Sequence, Tuple

# When running this file directly (e.g. `py simulators/sim_runner.py`), Python's
# import path does not include the repository root. Add it so `engine.*` and
# `player_logic.*` imports work.
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_REPO_ROOT))

from engine.deck_builders import creature_x, fill_deck_with_lands, land_basic, sorcery_placeholder
from engine.simplified_engine import Card, GameState, PlayerPolicy, SimplifiedGameEngine
from player_logic.basic_player import MaxDamagePlayer, PassOnlyPlayer, RandomPlayer

try:
    import yaml  # type: ignore
except ModuleNotFoundError as e:  # pragma: no cover
    raise ModuleNotFoundError(
        "Missing dependency 'PyYAML'. Install requirements with: pip install -r requirements.txt"
    ) from e

def _read_yaml(path: str) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    if not isinstance(data, dict):
        raise ValueError("YAML config must be a mapping at the root.")
    return data


def policy_from_name(name: str, *, seed: Optional[int] = None) -> PlayerPolicy:
    rng_seed = seed if seed is not None else 12345
    if name == "random":
        return RandomPlayer(rng=__import__("random").Random(rng_seed))
    if name == "pass":
        return PassOnlyPlayer()
    if name == "max_damage":
        return MaxDamagePlayer()
    raise ValueError(f"Unknown policy name: {name}")


def _card_from_spec(spec: Dict[str, Any]) -> Card:
    factory = spec.get("factory")
    if factory == "creature_x":
        x = int(spec["x"])
        return creature_x(x)
    if factory == "land_basic":
        name = str(spec.get("name", "Land"))
        return land_basic(name=name)
    if factory == "sorcery":
        name = str(spec["name"])
        mana_cost = int(spec["mana_cost"])
        return sorcery_placeholder(name=name, mana_cost=mana_cost)
    raise ValueError(f"Unknown card factory: {factory}")


def build_deck(deck_spec: Dict[str, Any]) -> List[Card]:
    """
    Deck spec format:

    deck:
      target_size: 40
      cards:
        - factory: creature_x
          x: 1
          count: 10
        - factory: creature_x
          x: 2
          count: 10
      fill_with_lands: true
      land_name: Land
    """

    target_size = int(deck_spec.get("target_size", 0))
    cards_spec = deck_spec.get("cards", [])
    if not isinstance(cards_spec, list):
        raise ValueError("deck.cards must be a list")

    deck: List[Card] = []
    for entry in cards_spec:
        if not isinstance(entry, dict):
            raise ValueError("Each deck.cards entry must be a mapping")
        count = int(entry.get("count", 1))
        card = _card_from_spec(entry)
        deck.extend([card] * count)

    fill_with_lands = bool(deck_spec.get("fill_with_lands", False))
    land_name = str(deck_spec.get("land_name", "Land"))
    if fill_with_lands:
        return fill_deck_with_lands(deck, target_size=target_size, land_factory=lambda: land_basic(name=land_name))

    if target_size and len(deck) != target_size:
        raise ValueError("Deck does not match target_size and fill_with_lands is false.")
    return deck


def run_single_simulation(
    *,
    deck_a: Sequence[Card],
    deck_b: Sequence[Card],
    policy_a: PlayerPolicy,
    policy_b: PlayerPolicy,
    seed: Optional[int] = None,
    starting_life: int = 20,
    opening_hand_size: int = 7,
) -> Dict[str, Any]:
    engine = SimplifiedGameEngine(
        starting_life=starting_life,
        opening_hand_size=opening_hand_size,
    )
    game: GameState = engine.run(decks=[list(deck_a), list(deck_b)], policies=[policy_a, policy_b], seed=seed)
    return {
        "winner_idx": game.winner_idx,
        "win_reason": game.win_reason,
        "turn_number": game.turn_number,
        "phase": game.phase,
        "player0_life": game.players[0].life,
        "player1_life": game.players[1].life,
        "logs": list(game.logs),
        "final_state": game.to_dict(),
    }


def _simulation_timestamp() -> str:
    """Local time, unique within the same process (includes microseconds)."""
    return datetime.now().strftime("%Y%m%d_%H%M%S_%f")


def _result_without_logs(result: Dict[str, Any]) -> Dict[str, Any]:
    return {k: v for k, v in result.items() if k != "logs"}


def write_simulation_to_dir(output_dir: Path, result: Dict[str, Any]) -> Tuple[Path, Path]:
    """
    Write machine-readable JSON (no embedded logs) and a human-readable .log file
    sharing the same timestamp stem under output_dir.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    stem = f"sim_{_simulation_timestamp()}"
    json_path = output_dir / f"{stem}.json"
    log_path = output_dir / f"{stem}.log"
    logs = result.get("logs", [])
    if not isinstance(logs, list):
        logs = list(logs)

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(_result_without_logs(result), f, indent=2)

    with open(log_path, "w", encoding="utf-8") as f:
        f.write("\n".join(str(line) for line in logs))
        if logs:
            f.write("\n")

    return json_path, log_path


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Run simplified card-game simulation.")
    parser.add_argument("--config", required=True, help="Path to YAML config file.")
    parser.add_argument(
        "--output",
        type=str,
        default="",
        help="Optional output directory; writes sim_<timestamp>.json and sim_<timestamp>.log.",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=None,
        help="If set, overrides game.seed from the YAML config (engine and policy RNG).",
    )
    args = parser.parse_args(argv)

    cfg = _read_yaml(args.config)

    game_cfg = cfg.get("game", {})
    starting_life = int(game_cfg.get("starting_life", 20))
    opening_hand_size = int(game_cfg.get("starting_hand_size", 7))
    seed: Optional[int] = None
    if "seed" in game_cfg and game_cfg["seed"] is not None:
        seed = int(game_cfg["seed"])
    if args.seed is not None:
        seed = args.seed

    players_cfg = cfg.get("players", [])
    if not isinstance(players_cfg, list) or len(players_cfg) != 2:
        raise ValueError("config.players must be a list of exactly 2 players")

    deck_a = build_deck(players_cfg[0].get("deck", {}))
    deck_b = build_deck(players_cfg[1].get("deck", {}))

    policy_a_name = str(players_cfg[0].get("policy", "random"))
    policy_b_name = str(players_cfg[1].get("policy", "random"))
    policy_a = policy_from_name(policy_a_name, seed=(seed or 0) + 10)
    policy_b = policy_from_name(policy_b_name, seed=(seed or 0) + 20)

    result = run_single_simulation(
        deck_a=deck_a,
        deck_b=deck_b,
        policy_a=policy_a,
        policy_b=policy_b,
        seed=seed,
        starting_life=starting_life,
        opening_hand_size=opening_hand_size,
    )

    if args.output:
        out_dir = Path(args.output).expanduser().resolve()
        if out_dir.exists() and not out_dir.is_dir():
            print(f"error: --output must be a directory, not a file: {out_dir}", file=sys.stderr)
            return 2
        write_simulation_to_dir(out_dir, result)
    else:
        print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

