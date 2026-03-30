from __future__ import annotations

from engine.deck_builders import creature_x, fill_deck_with_lands, land_basic, repeat_card
import pytest

def test_creature_x_shape() -> None:
    # in mtg arena:
    for i in range(1,10):
        c = creature_x(i)
        assert c.kind == "spell"
        assert c.spell_kind == "permanent"
        assert c.mana_cost == i
        assert c.power == i
        assert c.toughness == i


# @pytest.mark.skip(reason="not implemented")
# def test_creature_library_valid() -> None:
#     for creature_factory in creature_library:
#         c = creature_factory()
#         assert c is not None
#         assert c.kind == "spell"
#         assert c.spell_kind == "permanent"
#         assert c.power >=0
#         assert c.toughness >=0

        

def test_fill_deck_with_lands_to_target_size() -> None:
    base = [creature_x(1)] * 3
    deck = fill_deck_with_lands(base, target_size=10, land_factory=lambda: land_basic(name="Land"))
    assert len(deck) == 10
    assert sum(1 for c in deck if c.kind == "land") == 7


def test_repeat_card() -> None:
    c = land_basic(name="Land")
    xs = repeat_card(c, 4)
    assert len(xs) == 4
    assert all(x is c for x in xs)

def test_example() -> None:
    pass
    # setup

    # execute

    # assert