from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Any, Dict, List, Literal, Optional, Protocol, Sequence

Phase = Literal["untap", "upkeep", "draw", "main1", "combat", "main2", "end"]

CardKind = Literal["land", "spell"]
SpellKind = Literal["permanent", "sorcery"]
PermanentKind = Literal["land", "creature", "other"]


@dataclass(frozen=True)
class Card:
    """
    Card model based on currently confirmed rules in GAME_KNOWLEDGE/README.md.
    """

    name: str
    kind: CardKind

    # Spells
    mana_cost: int = 0
    spell_kind: Optional[SpellKind] = None

    # Creature stats (toughness unused for now, but present in state)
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

    def to_dict(self) -> Dict[str, Any]:
        return {
            "card": self.card.to_dict(),
            "permanent_kind": self.permanent_kind,
            "tapped": self.tapped,
        }

    @staticmethod
    def from_dict(data: Dict[str, Any]) -> "Permanent":
        return Permanent(
            card=Card.from_dict(data["card"]),
            permanent_kind=data["permanent_kind"],
            tapped=bool(data.get("tapped", False)),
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

    def to_dict(self) -> Dict[str, Any]:
        return {
            "players": [p.to_dict() for p in self.players],
            "turn_number": self.turn_number,
            "phase": self.phase,
            "active_player_idx": self.active_player_idx,
            "winner_idx": self.winner_idx,
            "win_reason": self.win_reason,
            "logs": list(self.logs),
        }

    @staticmethod
    def from_dict(data: Dict[str, Any]) -> "GameState":
        return GameState(
            players=[PlayerState.from_dict(p) for p in data["players"]],
            turn_number=int(data.get("turn_number", 1)),
            phase=data.get("phase", "untap"),
            active_player_idx=int(data.get("active_player_idx", 0)),
            winner_idx=data.get("winner_idx"),
            win_reason=data.get("win_reason"),
            logs=list(data.get("logs", [])),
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

        game = GameState(players=players, turn_number=1, phase="untap", active_player_idx=0)
        self._handle_phase_start(game)
        return game

    def is_game_over(self, game: GameState) -> bool:
        return game.winner_idx is not None

    def legal_actions(self, game: GameState, *, player_idx: int) -> List[Action]:
        if game.winner_idx is not None:
            return []
        if player_idx != game.active_player_idx:
            return []

        player = game.players[player_idx]
        phase = game.phase

        actions: List[Action] = [{"type": "end_phase"}]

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
            opp_idx = self._opponent_idx(game.active_player_idx)
            opp = game.players[opp_idx]
            total_damage = 0
            for perm in active.in_play:
                if perm.permanent_kind != "creature":
                    continue
                total_damage += int(perm.card.power or 0)
            if total_damage:
                opp.life -= total_damage
                self._log(
                    game,
                    f"Combat: player {game.active_player_idx} creatures deal {total_damage} damage to player {opp_idx} "
                    f"(life now {opp.life}).",
                )
            self._check_life_win(game)
            return

        # main1, main2, end: no automatic effects currently.

    def apply_action(self, game: GameState, *, action: Action, player_idx: int) -> None:
        if game.winner_idx is not None:
            return
        if player_idx != game.active_player_idx:
            raise ValueError("Only the active player may act.")

        player = game.players[player_idx]
        phase = game.phase
        action_type = action.get("type")

        if action_type == "end_phase":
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
            player.in_play.append(Permanent(card=card, permanent_kind="land", tapped=False))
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
            player.in_play.append(Permanent(card=card, permanent_kind=perm_kind, tapped=False))
            self._log(game, f"Player {player_idx} casts permanent {card.name} (cost={cost}).")
            return

        raise ValueError(f"Unknown action type: {action_type}")

    def step(self, game: GameState, *, policy_by_player: Sequence[PlayerPolicy]) -> None:
        if game.winner_idx is not None:
            return

        player_idx = game.active_player_idx
        actions = self.legal_actions(game, player_idx=player_idx)
        if not actions:
            self.apply_action(game, action={"type": "end_phase"}, player_idx=player_idx)
            return

        action = policy_by_player[player_idx].choose_action(
            player_idx=player_idx,
            game=game,
            legal_actions=actions,
        )
        if action not in actions:
            raise ValueError(f"Policy returned illegal action: {action}. Legal: {actions}.")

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

