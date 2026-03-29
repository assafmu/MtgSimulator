from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

_REPO_ROOT = Path(__file__).resolve().parents[1]


def test_yaml_config_load_and_build_decks() -> None:
    # Import here so tests can still be collected even if PyYAML isn't installed;
    # this test will fail with a clear message in that case.
    from simulators.sim_runner import build_deck, policy_from_name, run_single_simulation, _read_yaml

    cfg_text = """
game:
  starting_life: 20
  starting_hand_size: 7
  seed: 1
players:
  - policy: pass
    deck:
      target_size: 20
      cards:
        - factory: creature_x
          x: 1
          count: 4
      fill_with_lands: true
  - policy: pass
    deck:
      target_size: 20
      cards:
        - factory: creature_x
          x: 1
          count: 4
      fill_with_lands: true
"""

    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "c.yaml"
        p.write_text(cfg_text, encoding="utf-8")

        cfg = _read_yaml(str(p))
        assert "players" in cfg

        deck0 = build_deck(cfg["players"][0]["deck"])
        deck1 = build_deck(cfg["players"][1]["deck"])
        assert len(deck0) == 20
        assert len(deck1) == 20

        policy0 = policy_from_name("pass")
        policy1 = policy_from_name("pass")
        result = run_single_simulation(
            deck_a=deck0,
            deck_b=deck1,
            policy_a=policy0,
            policy_b=policy1,
            seed=1,
            starting_life=20,
            opening_hand_size=7,
        )
        assert "final_state" in result


def test_sim_runner_cli_seed_overrides_config_and_is_repeatable() -> None:
    """--seed must override YAML game.seed; same CLI seed => identical stdout JSON."""
    cfg_text = """
game:
  starting_life: 20
  starting_hand_size: 7
  seed: 1
players:
  - policy: pass
    deck:
      target_size: 10
      cards:
        - factory: creature_x
          x: 1
          count: 2
      fill_with_lands: true
  - policy: pass
    deck:
      target_size: 10
      cards:
        - factory: creature_x
          x: 1
          count: 2
      fill_with_lands: true
"""
    runner = _REPO_ROOT / "simulators" / "sim_runner.py"

    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "c.yaml"
        p.write_text(cfg_text, encoding="utf-8")

        def run_cli(extra: list[str]) -> subprocess.CompletedProcess[str]:
            return subprocess.run(
                [sys.executable, str(runner), "--config", str(p), *extra],
                cwd=str(_REPO_ROOT),
                capture_output=True,
                text=True,
                check=True,
            )

        baseline = run_cli([])
        override = run_cli(["--seed", "999"])
        assert baseline.stdout != override.stdout

        a = run_cli(["--seed", "42"])
        b = run_cli(["--seed", "42"])
        assert json.loads(a.stdout) == json.loads(b.stdout)


def test_build_deck_validates_target_size_when_not_filling() -> None:
    from simulators.sim_runner import build_deck

    with pytest.raises(ValueError):
        build_deck(
            {
                "target_size": 10,
                "cards": [{"factory": "creature_x", "x": 1, "count": 1}],
                "fill_with_lands": False,
            }
        )

