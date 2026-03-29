from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Any, Dict, List, Literal, Optional, Protocol, Sequence, Set, Tuple

Phase = Literal["untap", "upkeep", "draw", "main1", "combat", "main2", "end"]

CardKind = Literal["land", "spell"]
SpellKind = Literal["permanent", "sorcery"]
PermanentKind = Literal["land", "creature", "other"]

CombatStage = Literal["attackers", "blockers"]


@dataclass(frozen=True)
class Card:
    """
    Card model based on currently confirmed rules in GAME_KNOWLEDGE/README.md.
    Toughness is used in combat (blocked creature destruction).
    """

    name: str
    kind: CardKind

    # Spells
    mana_cost: int = 0
    spell_kind: Optional[SpellKind] = None

    # Creature stats
    power: Optional[int] = None
    toughness: Optional[int] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "kind": self.kind,
            "mana_cost": self.mana_cost,
            "spell_kind": self.spell_kind,
            "power": self.power,
            "toughness": self.toughness,
        }

    @staticmethod
    def from_dict(data: Dict[str, Any]) -> "Card":
        return Card(
            name=str(data["name"]),
            kind=data["kind"],
            mana_cost=int(data.get("mana_cost", 0)),
            spell_kind=data.get("spell_kind"),
            power=data.get("power"),
            toughness=data.get("toughness"),
        )


@dataclass
class Permanent:
    card: Card
    permanent_kind: PermanentKind
    tapped: bool = False
    permanent_id: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "card": self.card.to_dict(),
            "permanent_kind": self.permanent_kind,
            "tapped": self.tapped,
            "permanent_id": self.permanent_id,
        }

    @staticmethod
    def from_dict(data: Dict[str, Any]) -> "Permanent":
        return Permanent(
            card=Card.from_dict(data["card"]),
            permanent_kind=data["permanent_kind"],
            tapped=bool(data.get("tapped", False)),
            permanent_id=int(data.get("permanent_id", 0)),
        )


@dataclass
class CombatState:
    stage: CombatStage
    attacker_ids: List[int] = field(default_factory=list)
    """Declared block assignments: attacker permanent_id -> blocker permanent_id (defender's creatures)."""

    block_pairs: List[Tuple[int, int]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "stage": self.stage,
            "attacker_ids": list(self.attacker_ids),
            "block_pairs": [[a, b] for a, b in self.block_pairs],
        }

    @staticmethod
    def from_dict(data: Dict[str, Any]) -> "CombatState":
        raw_pairs = data.get("block_pairs", [])
        pairs: List[Tuple[int, int]] = []
        for item in raw_pairs:
            if isinstance(item, (list, tuple)) and len(item) == 2:
                pairs.append((int(item[0]), int(item[1])))
        return CombatState(
            stage=data["stage"],
            attacker_ids=[int(x) for x in data.get("attacker_ids", [])],
            block_pairs=pairs,
        )


@dataclass
class PlayerState:
    life: int = 20
    mana_pool: int = 0
    deck: List[Card] = field(default_factory=list)
    hand: List[Card] = field(default_factory=list)
    in_play: List[Permanent] = field(default_factory=list)
    graveyard: List[Card] = field(default_factory=list)
    land_played_this_turn: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "life": self.life,
            "mana_pool": self.mana_pool,
            "deck": [c.to_dict() for c in self.deck],
            "hand": [c.to_dict() for c in self.hand],
            "in_play": [p.to_dict() for p in self.in_play],
            "graveyard": [c.to_dict() for c in self.graveyard],
            "land_played_this_turn": self.land_played_this_turn,
        }

    @staticmethod
    def from_dict(data: Dict[str, Any]) -> "PlayerState":
        return PlayerState(
            life=int(data.get("life", 20)),
            mana_pool=int(data.get("mana_pool", 0)),
            deck=[Card.from_dict(c) for c in data.get("deck", [])],
            hand=[Card.from_dict(c) for c in data.get("hand", [])],
            in_play=[Permanent.from_dict(p) for p in data.get("in_play", [])],
            graveyard=[Card.from_dict(c) for c in data.get("graveyard", [])],
            land_played_this_turn=bool(data.get("land_played_this_turn", False)),
        )


@dataclass
class GameState:
    players: List[PlayerState]
    turn_number: int = 1
    phase: Phase = "untap"
    active_player_idx: int = 0
    winner_idx: Optional[int] = None
    win_reason: Optional[str] = None
    logs: List[str] = field(default_factory=list)
    combat: Optional[CombatState] = None
    next_permanent_id: int = 1

    def to_dict(self) -> Dict[str, Any]:
        return {
            "players": [p.to_dict() for p in self.players],
            "turn_number": self.turn_number,
            "phase": self.phase,
            "active_player_idx": self.active_player_idx,
            "winner_idx": self.winner_idx,
            "win_reason": self.win_reason,
            "logs": list(self.logs),
            "combat": None if self.combat is None else self.combat.to_dict(),
            "next_permanent_id": self.next_permanent_id,
        }

    @staticmethod
    def from_dict(data: Dict[str, Any]) -> "GameState":
        players = [PlayerState.from_dict(p) for p in data["players"]]
        combat_raw = data.get("combat")
        combat = None if combat_raw is None else CombatState.from_dict(combat_raw)
        next_id = int(data.get("next_permanent_id", 0))
        if next_id <= 0:
            max_id = 0
            for p in players:
                for perm in p.in_play:
                    max_id = max(max_id, perm.permanent_id)
            next_id = max_id + 1 if max_id > 0 else 1
        return GameState(
            players=players,
            turn_number=int(data.get("turn_number", 1)),
            phase=data.get("phase", "untap"),
            active_player_idx=int(data.get("active_player_idx", 0)),
            winner_idx=data.get("winner_idx"),
            win_reason=data.get("win_reason"),
            logs=list(data.get("logs", [])),
            combat=combat,
            next_permanent_id=next_id,
        )


class PlayerPolicy(Protocol):
    def choose_action(
        self,
        *,
        player_idx: int,
        game: GameState,
        legal_actions: Sequence[Dict[str, Any]],
    ) -> Dict[str, Any]: ...


Action = Dict[str, Any]


class SimplifiedGameEngine:
    def __init__(
        self,
        *,
        starting_life: int = 20,
        opening_hand_size: int = 7,
        rng: Optional[random.Random] = None,
    ) -> None:
        self.starting_life = starting_life
        self.opening_hand_size = opening_hand_size
        self._rng = rng or random.Random()

    def _opponent_idx(self, player_idx: int) -> int:
        return 1 - player_idx

    def _log(self, game: GameState, msg: str) -> None:
        game.logs.append(msg)

    def _assign_permanent_id(self, game: GameState, perm: Permanent) -> None:
        perm.permanent_id = game.next_permanent_id
        game.next_permanent_id += 1

    @staticmethod
    def _perm_by_id(player: PlayerState, permanent_id: int) -> Optional[Permanent]:
        for perm in player.in_play:
            if perm.permanent_id == permanent_id:
                return perm
        return None

    def _remove_perm_by_id(self, player: PlayerState, permanent_id: int) -> None:
        new_list: List[Permanent] = []
        for perm in player.in_play:
            if perm.permanent_id == permanent_id:
                player.graveyard.append(perm.card)
            else:
                new_list.append(perm)
        player.in_play = new_list

    def _eligible_attacker_ids(self, game: GameState) -> List[int]:
        active = game.players[game.active_player_idx]
        ids: List[int] = []
        for perm in active.in_play:
            if perm.permanent_kind != "creature":
                continue
            if perm.tapped:
                continue
            ids.append(perm.permanent_id)
        return sorted(ids)

    def _eligible_blocker_ids(self, game: GameState) -> List[int]:
        d_idx = self._opponent_idx(game.active_player_idx)
        defender = game.players[d_idx]
        ids: List[int] = []
        for perm in defender.in_play:
            if perm.permanent_kind != "creature":
                continue
            if perm.tapped:
                continue
            ids.append(perm.permanent_id)
        return sorted(ids)

    def sample_random_attack_declaration(self, game: GameState, rng: Optional[random.Random] = None) -> Action:
        r = rng or self._rng
        eligible = self._eligible_attacker_ids(game)
        k = r.randint(0, len(eligible))
        chosen = set(r.sample(eligible, k)) if eligible and k > 0 else set()
        return {"type": "declare_attackers", "attacker_ids": sorted(chosen)}

    def sample_random_block_declaration(self, game: GameState, rng: Optional[random.Random] = None) -> Action:
        r = rng or self._rng
        if game.combat is None or game.combat.stage != "blockers":
            return {"type": "declare_blockers", "blocks": []}
        attackers = list(game.combat.attacker_ids)
        blockers = self._eligible_blocker_ids(game)
        r.shuffle(attackers)
        used_blockers: Set[int] = set()
        pairs: List[Dict[str, int]] = []
        for aid in attackers:
            if not blockers:
                break
            if r.random() < 0.5:
                continue
            candidates = [b for b in blockers if b not in used_blockers]
            if not candidates:
                break
            b = r.choice(candidates)
            used_blockers.add(b)
            pairs.append({"attacker_id": aid, "blocker_id": b})
        return {"type": "declare_blockers", "blocks": pairs}

    def setup(self, decks: Sequence[Sequence[Card]], *, seed: Optional[int] = None) -> GameState:
        if seed is not None:
            self._rng = random.Random(seed)

        if len(decks) != 2:
            raise ValueError("SimplifiedGameEngine currently supports exactly 2 players.")

        players: List[PlayerState] = []
        for deck_cards in decks:
            deck = list(deck_cards)
            self._rng.shuffle(deck)
            ps = PlayerState(
                life=self.starting_life,
                mana_pool=0,
                deck=deck,
                hand=[],
                in_play=[],
                graveyard=[],
                land_played_this_turn=False,
            )
            for _ in range(min(self.opening_hand_size, len(ps.deck))):
                ps.hand.append(ps.deck.pop(0))
            players.append(ps)

        game = GameState(
            players=players,
            turn_number=1,
            phase="untap",
            active_player_idx=0,
            next_permanent_id=1,
        )
        self._handle_phase_start(game)
        return game

    def is_game_over(self, game: GameState) -> bool:
        return game.winner_idx is not None

    def acting_player_idx(self, game: GameState) -> int:
        if (
            game.phase == "combat"
            and game.combat is not None
            and game.combat.stage == "blockers"
        ):
            return self._opponent_idx(game.active_player_idx)
        return game.active_player_idx

    def legal_actions(self, game: GameState, *, player_idx: int) -> List[Action]:
        if game.winner_idx is not None:
            return []

        actor = self.acting_player_idx(game)
        if player_idx != actor:
            return []

        phase = game.phase

        if phase == "combat" and game.combat is not None:
            if game.combat.stage == "attackers":
                return [{"type": "declare_attackers", "attacker_ids": []}]
            if game.combat.stage == "blockers":
                return [{"type": "declare_blockers", "blocks": []}]

        if phase == "combat" and game.combat is None:
            if player_idx == game.active_player_idx:
                return [{"type": "end_phase"}]
            return []

        actions: List[Action] = [{"type": "end_phase"}]
        player = game.players[player_idx]

        if phase in ("main1", "main2"):
            for i, perm in enumerate(player.in_play):
                if perm.permanent_kind == "land" and not perm.tapped:
                    actions.append({"type": "tap_land", "in_play_index": i})

            if not player.land_played_this_turn:
                for i, card in enumerate(player.hand):
                    if card.kind == "land":
                        actions.append({"type": "play_land", "hand_index": i})

            for i, card in enumerate(player.hand):
                if card.kind != "spell":
                    continue
                if int(card.mana_cost) <= player.mana_pool:
                    actions.append({"type": "cast_spell", "hand_index": i})

        return actions

    def action_is_legal(self, game: GameState, *, player_idx: int, action: Action) -> bool:
        if game.winner_idx is not None:
            return False
        t = action.get("type")
        if t == "declare_attackers":
            return self._validate_declare_attackers(game, player_idx, action)
        if t == "declare_blockers":
            return self._validate_declare_blockers(game, player_idx, action)
        if t == "end_phase":
            if game.phase == "combat" and game.combat is not None:
                return False
            return player_idx == game.active_player_idx
        if player_idx != game.active_player_idx:
            return False
        return action in self.legal_actions(game, player_idx=player_idx)

    def _validate_declare_attackers(self, game: GameState, player_idx: int, action: Action) -> bool:
        if game.phase != "combat" or game.combat is None or game.combat.stage != "attackers":
            return False
        if player_idx != game.active_player_idx:
            return False
        raw = action.get("attacker_ids")
        if not isinstance(raw, list):
            return False
        ids = [int(x) for x in raw]
        if len(ids) != len(set(ids)):
            return False
        active = game.players[game.active_player_idx]
        eligible = set(self._eligible_attacker_ids(game))
        return all(i in eligible for i in ids)

    def _parse_block_pairs(self, action: Action) -> Optional[List[Tuple[int, int]]]:
        raw = action.get("blocks")
        if raw is None:
            return None
        if not isinstance(raw, list):
            return None
        out: List[Tuple[int, int]] = []
        for item in raw:
            if not isinstance(item, dict):
                return None
            if "attacker_id" not in item or "blocker_id" not in item:
                return None
            out.append((int(item["attacker_id"]), int(item["blocker_id"])))
        return out

    def _validate_declare_blockers(self, game: GameState, player_idx: int, action: Action) -> bool:
        if game.phase != "combat" or game.combat is None or game.combat.stage != "blockers":
            return False
        defender_idx = self._opponent_idx(game.active_player_idx)
        if player_idx != defender_idx:
            return False
        pairs = self._parse_block_pairs(action)
        if pairs is None:
            return False
        attacker_set = set(game.combat.attacker_ids)
        seen_attackers: Set[int] = set()
        seen_blockers: Set[int] = set()
        defender = game.players[defender_idx]
        active = game.players[game.active_player_idx]
        eligible_blockers = set(self._eligible_blocker_ids(game))
        for aid, bid in pairs:
            if aid not in attacker_set:
                return False
            if aid in seen_attackers:
                return False
            seen_attackers.add(aid)
            if bid in seen_blockers:
                return False
            seen_blockers.add(bid)
            if bid not in eligible_blockers:
                return False
            if self._perm_by_id(defender, bid) is None:
                return False
            if self._perm_by_id(active, aid) is None:
                return False
        return True

    def _reset_mana_pools(self, game: GameState) -> None:
        for p in game.players:
            p.mana_pool = 0

    def _check_life_win(self, game: GameState) -> None:
        for i, p in enumerate(game.players):
            if p.life <= 0:
                game.winner_idx = self._opponent_idx(i)
                game.win_reason = "life_reached_0"
                return

    def _advance_phase(self, game: GameState) -> None:
        order: List[Phase] = ["untap", "upkeep", "draw", "main1", "combat", "main2", "end"]
        idx = order.index(game.phase)
        if idx == len(order) - 1:
            game.active_player_idx = self._opponent_idx(game.active_player_idx)
            game.turn_number += 1
            game.phase = "untap"
            return
        game.phase = order[idx + 1]

    def _handle_phase_start(self, game: GameState) -> None:
        if game.winner_idx is not None:
            return

        # Mana pool resets between phases.
        self._reset_mana_pools(game)

        active = game.players[game.active_player_idx]

        if game.phase == "untap":
            for perm in active.in_play:
                perm.tapped = False
            active.land_played_this_turn = False
            self._log(game, f"Turn {game.turn_number}: player {game.active_player_idx} untaps.")
            return

        if game.phase == "upkeep":
            return

        if game.phase == "draw":
            if not active.deck:
                game.winner_idx = self._opponent_idx(game.active_player_idx)
                game.win_reason = "draw_from_empty_deck"
                self._log(game, f"Player {game.active_player_idx} tried to draw from empty deck.")
                return
            active.hand.append(active.deck.pop(0))
            self._log(game, f"Player {game.active_player_idx} draws a card.")
            return

        if game.phase == "combat":
            game.combat = CombatState(stage="attackers", attacker_ids=[], block_pairs=[])
            self._log(game, f"Combat: player {game.active_player_idx} may declare attackers.")
            return

        # main1, main2, end: no automatic effects currently.

    def _resolve_combat(self, game: GameState, attacker_ids: List[int], block_map: Dict[int, int]) -> None:
        active_idx = game.active_player_idx
        def_idx = self._opponent_idx(active_idx)
        active = game.players[active_idx]
        defender = game.players[def_idx]

        damage_to_defender = 0
        destroy_ids: Set[Tuple[int, int]] = set()

        for aid in attacker_ids:
            att = self._perm_by_id(active, aid)
            if att is None:
                continue
            power = int(att.card.power or 0)
            tough = int(att.card.toughness or 0)
            if aid not in block_map:
                damage_to_defender += power
                continue
            bid = block_map[aid]
            blk = self._perm_by_id(defender, bid)
            if blk is None:
                damage_to_defender += power
                continue
            bp = int(blk.card.power or 0)
            bt = int(blk.card.toughness or 0)
            if power >= bt:
                destroy_ids.add((def_idx, bid))
            if bp >= tough:
                destroy_ids.add((active_idx, aid))

        if damage_to_defender:
            defender.life -= damage_to_defender
            self._log(
                game,
                f"Combat: unblocked attackers deal {damage_to_defender} to player {def_idx} "
                f"(life now {defender.life}).",
            )

        for pl_idx, pid in sorted(destroy_ids, key=lambda x: (x[0], x[1])):
            p = game.players[pl_idx]
            if self._perm_by_id(p, pid) is not None:
                self._remove_perm_by_id(p, pid)
                self._log(game, f"Combat: destroyed permanent {pid} (player {pl_idx}).")

        self._check_life_win(game)

    def apply_action(self, game: GameState, *, action: Action, player_idx: int) -> None:
        if game.winner_idx is not None:
            return

        action_type = action.get("type")

        if action_type == "declare_attackers":
            if not self._validate_declare_attackers(game, player_idx, action):
                raise ValueError("Illegal declare_attackers action.")
            ids = sorted(set(int(x) for x in action["attacker_ids"]))
            active = game.players[game.active_player_idx]
            for aid in ids:
                perm = self._perm_by_id(active, aid)
                assert perm is not None
                perm.tapped = True
            if not ids:
                game.combat = None
                self._log(game, "Combat: no attackers declared.")
            else:
                assert game.combat is not None
                game.combat.attacker_ids = ids
                game.combat.stage = "blockers"
                game.combat.block_pairs = []
                self._log(
                    game,
                    f"Combat: player {game.active_player_idx} attacks with {len(ids)} creature(s); "
                    f"player {self._opponent_idx(game.active_player_idx)} declares blockers.",
                )
            return

        if action_type == "declare_blockers":
            if not self._validate_declare_blockers(game, player_idx, action):
                raise ValueError("Illegal declare_blockers action.")
            pairs = self._parse_block_pairs(action)
            assert pairs is not None
            block_map = {a: b for a, b in pairs}
            assert game.combat is not None
            atk_ids = list(game.combat.attacker_ids)
            game.combat.block_pairs = list(pairs)
            game.combat = None
            self._resolve_combat(game, atk_ids, block_map)
            return

        if player_idx != game.active_player_idx:
            raise ValueError("Only the active player may act.")

        player = game.players[player_idx]
        phase = game.phase

        if action_type == "end_phase":
            if phase == "combat" and game.combat is not None:
                raise ValueError("Cannot end combat phase before combat resolves.")
            self._advance_phase(game)
            self._handle_phase_start(game)
            return

        if phase not in ("main1", "main2"):
            raise ValueError(f"Actions other than end_phase are not legal in phase={phase}.")

        if action_type == "tap_land":
            idx = int(action["in_play_index"])
            perm = player.in_play[idx]
            if perm.permanent_kind != "land":
                raise ValueError("Only lands can be tapped for mana.")
            if perm.tapped:
                raise ValueError("Land is already tapped.")
            perm.tapped = True
            player.mana_pool += 1
            self._log(game, f"Player {player_idx} taps a land (+1 mana; pool={player.mana_pool}).")
            return

        if action_type == "play_land":
            if player.land_played_this_turn:
                raise ValueError("Already played a land this turn.")
            hand_index = int(action["hand_index"])
            card = player.hand[hand_index]
            if card.kind != "land":
                raise ValueError("Selected card is not a land.")
            player.hand.pop(hand_index)
            perm = Permanent(card=card, permanent_kind="land", tapped=False)
            self._assign_permanent_id(game, perm)
            player.in_play.append(perm)
            player.land_played_this_turn = True
            self._log(game, f"Player {player_idx} plays land {card.name}.")
            return

        if action_type == "cast_spell":
            hand_index = int(action["hand_index"])
            card = player.hand[hand_index]
            if card.kind != "spell":
                raise ValueError("Selected card is not a spell.")
            if card.spell_kind not in ("permanent", "sorcery"):
                raise ValueError("Spell must declare spell_kind.")
            cost = int(card.mana_cost)
            if cost > player.mana_pool:
                raise ValueError("Not enough mana in mana pool.")

            player.mana_pool -= cost
            player.hand.pop(hand_index)

            if card.spell_kind == "sorcery":
                player.graveyard.append(card)
                self._log(game, f"Player {player_idx} casts sorcery {card.name} (cost={cost}).")
                return

            perm_kind: PermanentKind = "other"
            if card.power is not None or card.toughness is not None:
                perm_kind = "creature"
            perm = Permanent(card=card, permanent_kind=perm_kind, tapped=False)
            self._assign_permanent_id(game, perm)
            player.in_play.append(perm)
            self._log(game, f"Player {player_idx} casts permanent {card.name} (cost={cost}).")
            return

        raise ValueError(f"Unknown action type: {action_type}")

    def step(self, game: GameState, *, policy_by_player: Sequence[PlayerPolicy]) -> None:
        if game.winner_idx is not None:
            return

        player_idx = self.acting_player_idx(game)
        actions = self.legal_actions(game, player_idx=player_idx)
        if not actions:
            self.apply_action(game, action={"type": "end_phase"}, player_idx=game.active_player_idx)
            return

        action = policy_by_player[player_idx].choose_action(
            player_idx=player_idx,
            game=game,
            legal_actions=actions,
        )
        if not self.action_is_legal(game, player_idx=player_idx, action=action):
            raise ValueError(f"Policy returned illegal action: {action}. Legal menu: {actions}.")

        self.apply_action(game, action=action, player_idx=player_idx)

        if game.winner_idx is None:
            self._check_life_win(game)

    def run(
        self,
        *,
        decks: Sequence[Sequence[Card]],
        policies: Sequence[PlayerPolicy],
        seed: Optional[int] = None,
    ) -> GameState:
        if len(policies) != 2:
            raise ValueError("SimplifiedGameEngine currently supports exactly 2 players.")

        game = self.setup(decks=decks, seed=seed)
        while not self.is_game_over(game):
            self.step(game, policy_by_player=policies)
        return game
