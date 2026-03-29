from __future__ import annotations

from engine.deck_builders import creature_x, land_basic
from engine.simplified_engine import GameState, Permanent, PlayerState


def test_gamestate_roundtrip_to_from_dict() -> None:
    p0 = PlayerState(
        life=20,
        mana_pool=1,
        deck=[land_basic(name="Land")],
        hand=[creature_x(2)],
        in_play=[Permanent(card=land_basic(name="Land"), permanent_kind="land", tapped=True)],
        graveyard=[],
        land_played_this_turn=True,
    )
    p1 = PlayerState(life=18)
    game = GameState(players=[p0, p1], turn_number=3, phase="main1", active_player_idx=0, winner_idx=None, logs=["x"])

    data = game.to_dict()
    restored = GameState.from_dict(data)

    assert restored.to_dict() == data

