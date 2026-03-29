from __future__ import annotations

from engine.deck_builders import creature_x, fill_deck_with_lands, land_basic, sorcery_placeholder
from engine.simplified_engine import Card, Permanent, SimplifiedGameEngine


def _two_land_deck(n: int) -> list[Card]:
    return [land_basic(name="Land") for _ in range(n)]


def test_setup_opening_hand_and_starting_life() -> None:
    engine = SimplifiedGameEngine(starting_life=20, opening_hand_size=7)
    deck0 = fill_deck_with_lands([], target_size=40, land_factory=lambda: land_basic(name="Land"))
    deck1 = fill_deck_with_lands([], target_size=40, land_factory=lambda: land_basic(name="Land"))
    game = engine.setup([deck0, deck1], seed=1)

    assert game.players[0].life == 20
    assert game.players[1].life == 20
    assert len(game.players[0].hand) == 7
    assert len(game.players[1].hand) == 7
    assert game.phase == "untap"


def test_draw_from_empty_deck_ends_game() -> None:
    engine = SimplifiedGameEngine(opening_hand_size=0)
    game = engine.setup([[], []], seed=1)

    # Move to draw phase.
    engine.apply_action(game, action={"type": "end_phase"}, player_idx=0)  # upkeep
    engine.apply_action(game, action={"type": "end_phase"}, player_idx=0)  # draw

    assert game.winner_idx == 1
    assert game.win_reason == "draw_from_empty_deck"


def test_mana_pool_resets_between_phases() -> None:
    engine = SimplifiedGameEngine(opening_hand_size=0)
    game = engine.setup([_two_land_deck(2), _two_land_deck(2)], seed=1)

    # Put a land in play for player 0.
    game.players[0].hand.append(land_basic(name="Land"))

    # Advance to main1.
    for _ in range(3):
        engine.apply_action(game, action={"type": "end_phase"}, player_idx=0)
    assert game.phase == "main1"

    engine.apply_action(game, action={"type": "play_land", "hand_index": 0}, player_idx=0)
    engine.apply_action(game, action={"type": "tap_land", "in_play_index": 0}, player_idx=0)
    assert game.players[0].mana_pool == 1

    # End phase -> combat should reset mana pool.
    engine.apply_action(game, action={"type": "end_phase"}, player_idx=0)
    assert game.phase == "combat"
    assert game.players[0].mana_pool == 0


def test_one_land_per_turn_across_both_mains() -> None:
    engine = SimplifiedGameEngine(opening_hand_size=0)
    game = engine.setup([_two_land_deck(2), _two_land_deck(2)], seed=1)
    game.players[0].hand.extend([land_basic(name="L1"), land_basic(name="L2")])

    # Go to main1.
    for _ in range(3):
        engine.apply_action(game, action={"type": "end_phase"}, player_idx=0)
    assert game.phase == "main1"

    engine.apply_action(game, action={"type": "play_land", "hand_index": 0}, player_idx=0)
    assert game.players[0].land_played_this_turn is True

    # Move to main2 (combat requires declare steps, then active ends phase).
    engine.apply_action(game, action={"type": "end_phase"}, player_idx=0)  # enter combat
    engine.apply_action(
        game, action={"type": "declare_attackers", "attacker_ids": []}, player_idx=0
    )
    engine.apply_action(game, action={"type": "end_phase"}, player_idx=0)  # main2
    assert game.phase == "main2"

    # Should be illegal to play second land this turn.
    legal = engine.legal_actions(game, player_idx=0)
    assert all(a.get("type") != "play_land" for a in legal)


def test_sorcery_goes_to_graveyard() -> None:
    engine = SimplifiedGameEngine(opening_hand_size=0)
    game = engine.setup([_two_land_deck(3), _two_land_deck(3)], seed=1)

    # Prepare: land in play, mana, and a sorcery in hand.
    game.players[0].hand.append(land_basic(name="Land"))
    game.players[0].hand.append(sorcery_placeholder(name="Sorc", mana_cost=1))

    # Go to main1.
    for _ in range(3):
        engine.apply_action(game, action={"type": "end_phase"}, player_idx=0)

    engine.apply_action(game, action={"type": "play_land", "hand_index": 0}, player_idx=0)
    engine.apply_action(game, action={"type": "tap_land", "in_play_index": 0}, player_idx=0)

    # Sorcery is now castable.
    legal = engine.legal_actions(game, player_idx=0)
    cast_actions = [a for a in legal if a.get("type") == "cast_spell"]
    assert len(cast_actions) == 1
    engine.apply_action(game, action=cast_actions[0], player_idx=0)

    assert len(game.players[0].graveyard) == 1
    assert game.players[0].graveyard[0].name == "Sorc"


def test_combat_unblocked_damage_equals_sum_of_attacker_powers() -> None:
    engine = SimplifiedGameEngine(opening_hand_size=0)
    game = engine.setup([_two_land_deck(10), _two_land_deck(10)], seed=1)

    c2 = creature_x(2)
    c3 = creature_x(3)
    game.players[0].in_play.append(
        Permanent(card=c2, permanent_kind="creature", permanent_id=1)
    )
    game.players[0].in_play.append(
        Permanent(card=c3, permanent_kind="creature", permanent_id=2)
    )
    game.next_permanent_id = 3

    for _ in range(4):
        engine.apply_action(game, action={"type": "end_phase"}, player_idx=0)
    assert game.phase == "combat"
    assert game.combat is not None and game.combat.stage == "attackers"

    engine.apply_action(
        game, action={"type": "declare_attackers", "attacker_ids": [1, 2]}, player_idx=0
    )
    engine.apply_action(game, action={"type": "declare_blockers", "blocks": []}, player_idx=1)

    assert game.players[1].life == 20 - (2 + 3)
    assert game.combat is None
    assert all(p.tapped for p in game.players[0].in_play if p.permanent_kind == "creature")

