from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Protocol, Sequence


class GameState(Protocol):
    """
    Protocol subset used by player policies.
    """

    players: Sequence[Any]
    winner_idx: Optional[int]
    turn_number: int
    phase: str
    active_player_idx: int


class PlayerPolicy(Protocol):
    def choose_action(
        self,
        *,
        player_idx: int,
        game: GameState,
        legal_actions: Sequence[Dict[str, Any]],
    ) -> Dict[str, Any]: ...


@dataclass
class RandomPlayer:
    rng: random.Random = random.Random()

    def choose_action(
        self,
        *,
        player_idx: int,
        game: GameState,
        legal_actions: Sequence[Dict[str, Any]],
    ) -> Dict[str, Any]:
        return self.rng.choice(list(legal_actions))


@dataclass
class PassOnlyPlayer:
    def choose_action(
        self,
        *,
        player_idx: int,
        game: GameState,
        legal_actions: Sequence[Dict[str, Any]],
    ) -> Dict[str, Any]:
        for a in legal_actions:
            if a.get("type") == "end_phase":
                return a
        return list(legal_actions)[0]


@dataclass
class MaxDamagePlayer:
    """
    Simple heuristic policy for the phase-based engine.

    Priority during main phases:
    - cast the highest-power creature spell available in hand (if legal)
    - otherwise play a land (if legal)
    - otherwise tap a land (to enable casting later in the phase)
    - otherwise end the phase
    """

    def choose_action(
        self,
        *,
        player_idx: int,
        game: GameState,
        legal_actions: Sequence[Dict[str, Any]],
    ) -> Dict[str, Any]:
        player = game.players[player_idx]
        hand = player.hand

        best_cast: Optional[Dict[str, Any]] = None
        best_power = -1
        for a in legal_actions:
            if a.get("type") != "cast_spell":
                continue
            hand_index = int(a["hand_index"])
            card = hand[hand_index]
            power = int(getattr(card, "power", 0) or 0)
            if power > best_power:
                best_power = power
                best_cast = a
        if best_cast is not None:
            return best_cast

        for a in legal_actions:
            if a.get("type") == "play_land":
                return a

        for a in legal_actions:
            if a.get("type") == "tap_land":
                return a

        for a in legal_actions:
            if a.get("type") == "end_phase":
                return a

        return list(legal_actions)[0]

