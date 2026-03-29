from __future__ import annotations

import pytest

from engine.deck_builders import creature_x, land_basic
from engine.simplified_engine import Card, Permanent, SimplifiedGameEngine


def _lands(n: int) -> list[Card]:
    return [land_basic(name="Land") for _ in range(n)]


def _advance_to_combat(engine: SimplifiedGameEngine, game) -> None:
    for _ in range(4):
        engine.apply_action(game, action={"type": "end_phase"}, player_idx=0)
    assert game.phase == "combat"
    assert game.combat is not None


def test_combat_zero_attackers_is_no_op() -> None:
    engine = SimplifiedGameEngine(opening_hand_size=0)
    game = engine.setup([_lands(10), _lands(10)], seed=1)
    _advance_to_combat(engine, game)
    engine.apply_action(game, action={"type": "declare_attackers", "attacker_ids": []}, player_idx=0)
    assert game.players[1].life == 20
    assert game.combat is None


def test_blocked_2_2_vs_2_2_both_destroyed() -> None:
    engine = SimplifiedGameEngine(opening_hand_size=0)
    game = engine.setup([_lands(10), _lands(10)], seed=1)
    # Attacker 2/2 id=1, blocker 2/2 id=2
    game.players[0].in_play.append(
        Permanent(card=creature_x(2), permanent_kind="creature", permanent_id=1)
    )
    game.players[1].in_play.append(
        Permanent(card=creature_x(2), permanent_kind="creature", permanent_id=2)
    )
    game.next_permanent_id = 3
    _advance_to_combat(engine, game)
    engine.apply_action(game, action={"type": "declare_attackers", "attacker_ids": [1]}, player_idx=0)
    engine.apply_action(
        game,
        action={"type": "declare_blockers", "blocks": [{"attacker_id": 1, "blocker_id": 2}]},
        player_idx=1,
    )
    assert game.players[1].life == 20
    assert len(game.players[0].in_play) == 0
    assert len(game.players[1].in_play) == 0
    assert len(game.players[0].graveyard) == 1
    assert len(game.players[1].graveyard) == 1


def test_blocked_3_2_vs_1_3_only_blocker_destroyed() -> None:
    """Blocker 1/3 vs attacker 3/2: 3 >= 3 kills blocker; 1 < 2 does not kill attacker."""
    engine = SimplifiedGameEngine(opening_hand_size=0)
    game = engine.setup([_lands(10), _lands(10)], seed=1)
    att = Card(
        name="A",
        kind="spell",
        mana_cost=3,
        spell_kind="permanent",
        power=3,
        toughness=2,
    )
    blk = Card(
        name="B",
        kind="spell",
        mana_cost=1,
        spell_kind="permanent",
        power=1,
        toughness=3,
    )
    game.players[0].in_play.append(Permanent(card=att, permanent_kind="creature", permanent_id=1))
    game.players[1].in_play.append(Permanent(card=blk, permanent_kind="creature", permanent_id=2))
    game.next_permanent_id = 3
    _advance_to_combat(engine, game)
    engine.apply_action(game, action={"type": "declare_attackers", "attacker_ids": [1]}, player_idx=0)
    engine.apply_action(
        game,
        action={"type": "declare_blockers", "blocks": [{"attacker_id": 1, "blocker_id": 2}]},
        player_idx=1,
    )
    assert len(game.players[0].in_play) == 1
    assert game.players[0].in_play[0].card.name == "A"
    assert len(game.players[1].in_play) == 0


def test_blocked_1_5_vs_1_5_neither_destroyed() -> None:
    engine = SimplifiedGameEngine(opening_hand_size=0)
    game = engine.setup([_lands(10), _lands(10)], seed=1)
    c15 = Card(
        name="1/5",
        kind="spell",
        mana_cost=1,
        spell_kind="permanent",
        power=1,
        toughness=5,
    )
    game.players[0].in_play.append(Permanent(card=c15, permanent_kind="creature", permanent_id=1))
    game.players[1].in_play.append(
        Permanent(card=c15, permanent_kind="creature", permanent_id=2)
    )
    game.next_permanent_id = 3
    _advance_to_combat(engine, game)
    engine.apply_action(game, action={"type": "declare_attackers", "attacker_ids": [1]}, player_idx=0)
    engine.apply_action(
        game,
        action={"type": "declare_blockers", "blocks": [{"attacker_id": 1, "blocker_id": 2}]},
        player_idx=1,
    )
    assert len(game.players[0].in_play) == 1
    assert len(game.players[1].in_play) == 1


def test_mixed_blocked_and_unblocked() -> None:
    engine = SimplifiedGameEngine(opening_hand_size=0)
    game = engine.setup([_lands(10), _lands(10)], seed=1)
    game.players[0].in_play.append(
        Permanent(card=creature_x(4), permanent_kind="creature", permanent_id=1)
    )
    game.players[0].in_play.append(
        Permanent(card=creature_x(2), permanent_kind="creature", permanent_id=2)
    )
    game.players[1].in_play.append(
        Permanent(card=creature_x(1), permanent_kind="creature", permanent_id=3)
    )
    game.next_permanent_id = 4
    _advance_to_combat(engine, game)
    engine.apply_action(
        game, action={"type": "declare_attackers", "attacker_ids": [1, 2]}, player_idx=0
    )
    engine.apply_action(
        game,
        action={"type": "declare_blockers", "blocks": [{"attacker_id": 1, "blocker_id": 3}]},
        player_idx=1,
    )
    # id2 unblocked: 2 to life; id1 blocked by 3: 4 >= 1 kills blocker, 1 < 4 blocker does not kill attacker
    assert game.players[1].life == 20 - 2
    assert len(game.players[1].in_play) == 0
    assert len(game.players[0].in_play) == 2


def test_illegal_tapped_creature_cannot_attack() -> None:
    engine = SimplifiedGameEngine(opening_hand_size=0)
    game = engine.setup([_lands(10), _lands(10)], seed=1)
    game.players[0].in_play.append(
        Permanent(card=creature_x(2), permanent_kind="creature", tapped=True, permanent_id=1)
    )
    game.next_permanent_id = 2
    _advance_to_combat(engine, game)
    with pytest.raises(ValueError):
        engine.apply_action(
            game, action={"type": "declare_attackers", "attacker_ids": [1]}, player_idx=0
        )


def test_illegal_tapped_blocker() -> None:
    engine = SimplifiedGameEngine(opening_hand_size=0)
    game = engine.setup([_lands(10), _lands(10)], seed=1)
    game.players[0].in_play.append(
        Permanent(card=creature_x(2), permanent_kind="creature", permanent_id=1)
    )
    game.players[1].in_play.append(
        Permanent(card=creature_x(2), permanent_kind="creature", tapped=True, permanent_id=2)
    )
    game.next_permanent_id = 3
    _advance_to_combat(engine, game)
    engine.apply_action(game, action={"type": "declare_attackers", "attacker_ids": [1]}, player_idx=0)
    with pytest.raises(ValueError):
        engine.apply_action(
            game,
            action={"type": "declare_blockers", "blocks": [{"attacker_id": 1, "blocker_id": 2}]},
            player_idx=1,
        )


def test_illegal_two_blockers_same_attacker() -> None:
    engine = SimplifiedGameEngine(opening_hand_size=0)
    game = engine.setup([_lands(10), _lands(10)], seed=1)
    game.players[0].in_play.append(
        Permanent(card=creature_x(2), permanent_kind="creature", permanent_id=1)
    )
    game.players[1].in_play.extend(
        [
            Permanent(card=creature_x(1), permanent_kind="creature", permanent_id=2),
            Permanent(card=creature_x(1), permanent_kind="creature", permanent_id=3),
        ]
    )
    game.next_permanent_id = 4
    _advance_to_combat(engine, game)
    engine.apply_action(game, action={"type": "declare_attackers", "attacker_ids": [1]}, player_idx=0)
    with pytest.raises(ValueError):
        engine.apply_action(
            game,
            action={
                "type": "declare_blockers",
                "blocks": [
                    {"attacker_id": 1, "blocker_id": 2},
                    {"attacker_id": 1, "blocker_id": 3},
                ],
            },
            player_idx=1,
        )


def test_illegal_same_blocker_two_attackers() -> None:
    engine = SimplifiedGameEngine(opening_hand_size=0)
    game = engine.setup([_lands(10), _lands(10)], seed=1)
    game.players[0].in_play.extend(
        [
            Permanent(card=creature_x(1), permanent_kind="creature", permanent_id=1),
            Permanent(card=creature_x(1), permanent_kind="creature", permanent_id=2),
        ]
    )
    game.players[1].in_play.append(
        Permanent(card=creature_x(3), permanent_kind="creature", permanent_id=3)
    )
    game.next_permanent_id = 4
    _advance_to_combat(engine, game)
    engine.apply_action(
        game, action={"type": "declare_attackers", "attacker_ids": [1, 2]}, player_idx=0
    )
    with pytest.raises(ValueError):
        engine.apply_action(
            game,
            action={
                "type": "declare_blockers",
                "blocks": [
                    {"attacker_id": 1, "blocker_id": 3},
                    {"attacker_id": 2, "blocker_id": 3},
                ],
            },
            player_idx=1,
        )


def test_acting_player_idx_defender_during_blockers() -> None:
    engine = SimplifiedGameEngine(opening_hand_size=0)
    game = engine.setup([_lands(10), _lands(10)], seed=1)
    game.players[0].in_play.append(
        Permanent(card=creature_x(1), permanent_kind="creature", permanent_id=1)
    )
    game.next_permanent_id = 2
    _advance_to_combat(engine, game)
    assert engine.acting_player_idx(game) == 0
    engine.apply_action(game, action={"type": "declare_attackers", "attacker_ids": [1]}, player_idx=0)
    assert engine.acting_player_idx(game) == 1
