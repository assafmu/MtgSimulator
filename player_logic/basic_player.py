from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Protocol, Sequence, Set

from engine.simplified_engine import SimplifiedGameEngine


class GameState(Protocol):
    """
    Protocol subset used by player policies.
    """

    players: Sequence[Any]
    winner_idx: Optional[int]
    turn_number: int
    phase: str
    active_player_idx: int
    combat: Any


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
        if game.phase == "combat" and game.combat is not None:
            eng = SimplifiedGameEngine(rng=self.rng)
            if game.combat.stage == "attackers":
                return eng.sample_random_attack_declaration(game, self.rng)
            if game.combat.stage == "blockers":
                return eng.sample_random_block_declaration(game, self.rng)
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
        if game.phase == "combat" and game.combat is not None:
            if game.combat.stage == "attackers" and player_idx == game.active_player_idx:
                return {"type": "declare_attackers", "attacker_ids": []}
            if game.combat.stage == "blockers" and player_idx != game.active_player_idx:
                return {"type": "declare_blockers", "blocks": []}
        for a in legal_actions:
            if a.get("type") == "end_phase":
                return a
        return list(legal_actions)[0]


@dataclass
class MaxDamagePlayer:
    """
    Heuristic policy for the phase-based engine.

    Combat (when ``game.combat`` is set):
    - Active player declares all untapped creatures as attackers.
    - Defending player assigns blockers greedily: process attackers by descending power;
      assign the smallest eligible blocker (by permanent_id order) that can kill the
      attacker (blocker power >= attacker toughness), each blocker at most once.

    Main phases:
    - Cast the highest-power creature spell available (if legal)
    - Otherwise play a land (if legal)
    - Otherwise tap a land
    - Otherwise end the phase
    """

    def _max_damage_declare_blockers(self, eng: SimplifiedGameEngine, game: GameState) -> Dict[str, Any]:
        assert game.combat is not None
        active_idx = game.active_player_idx
        def_idx = 1 - active_idx

        def att_power(aid: int) -> int:
            p = eng._perm_by_id(game.players[active_idx], aid)
            return int(p.card.power or 0) if p else 0

        attackers = sorted(game.combat.attacker_ids, key=lambda x: -att_power(x))
        eligible = sorted(eng._eligible_blocker_ids(game))
        used: Set[int] = set()
        pairs: List[Dict[str, int]] = []

        for aid in attackers:
            perm_att = eng._perm_by_id(game.players[active_idx], aid)
            if perm_att is None:
                continue
            att_tough = int(perm_att.card.toughness or 0)
            chosen: Optional[int] = None
            for bid in eligible:
                if bid in used:
                    continue
                blk = eng._perm_by_id(game.players[def_idx], bid)
                if blk is None:
                    continue
                bp = int(blk.card.power or 0)
                if bp >= att_tough:
                    chosen = bid
                    break
            if chosen is not None:
                pairs.append({"attacker_id": aid, "blocker_id": chosen})
                used.add(chosen)

        return {"type": "declare_blockers", "blocks": pairs}

    def choose_action(
        self,
        *,
        player_idx: int,
        game: GameState,
        legal_actions: Sequence[Dict[str, Any]],
    ) -> Dict[str, Any]:
        eng = SimplifiedGameEngine()

        if game.phase == "combat" and game.combat is not None:
            if game.combat.stage == "attackers" and player_idx == game.active_player_idx:
                ids = eng._eligible_attacker_ids(game)
                return {"type": "declare_attackers", "attacker_ids": ids}
            if game.combat.stage == "blockers" and player_idx != game.active_player_idx:
                return self._max_damage_declare_blockers(eng, game)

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
