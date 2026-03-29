from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Iterable, List, Sequence

from engine.simplified_engine import Card


def land_basic(*, name: str = "Land") -> Card:
    return Card(name=name, kind="land")


def creature_x(
    x: int,
    *,
    name_template: str = "Creature {x}/{x} (cost {x})",
) -> Card:
    """
    Example creature per GAME_KNOWLEDGE/README.md:
    costs X mana, has X power, X toughness (toughness currently unused by rules).
    """

    return Card(
        name=name_template.format(x=x),
        kind="spell",
        mana_cost=int(x),
        spell_kind="permanent",
        power=int(x),
        toughness=int(x),
    )


def sorcery_placeholder(*, name: str, mana_cost: int) -> Card:
    """
    Sorcery effects are card-defined and not implemented yet; this factory provides
    a configurable sorcery shell that resolves then goes to graveyard.
    """

    return Card(
        name=name,
        kind="spell",
        mana_cost=int(mana_cost),
        spell_kind="sorcery",
    )


def repeat_card(card: Card, n: int) -> List[Card]:
    if n < 0:
        raise ValueError("n must be >= 0")
    return [card for _ in range(n)]


def fill_deck_with_lands(
    deck: Sequence[Card],
    *,
    target_size: int,
    land_factory: Callable[[], Card] = land_basic,
) -> List[Card]:
    if target_size < 0:
        raise ValueError("target_size must be >= 0")
    if len(deck) > target_size:
        raise ValueError("deck is already larger than target_size")

    out = list(deck)
    while len(out) < target_size:
        out.append(land_factory())
    return out


def flatten(groups: Iterable[Iterable[Card]]) -> List[Card]:
    out: List[Card] = []
    for g in groups:
        out.extend(list(g))
    return out

