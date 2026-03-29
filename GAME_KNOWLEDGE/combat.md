# Combat (confirmed spec — not yet implemented)

This document defines how the **Combat** turn stage works. Until the engine follows these rules, behavior may still match the older simplified combat model.

## Overview

Combat resolves in this conceptual order:

1. The **attacking player** (the turn’s active player) **declares attackers**: any subset of creatures they control (including possibly none).
2. The **defending player** **declares blockers**: for each attacking creature, they may assign **at most one** creature they control to block that attacker. A given defending creature may block **at most one** attacker.
3. **Damage** is dealt **simultaneously** after blockers are declared.

## Tapping

- When a creature is declared as an **attacking** creature, it becomes **tapped** as part of that declaration.
- A creature may be declared as a **blocker** only if it is **untapped**.
- Whether an **already-tapped** creature can be declared as an attacker, and whether **blocking** taps the blocker, are **TBD** unless added here.

## Blocking constraints

- **One blocker per attacker**: each attacking creature can be blocked by **at most one** creature.
- **One attacker per blocker**: each blocking creature can be assigned to **at most one** attacking creature.

## Damage to the defending player

- Each **unblocked** attacking creature deals **combat damage** equal to its **power** to the **defending player’s life**.
- Blocked attackers do **not** deal this “unblocked” damage to the defending player’s life from this rule alone (see creature-vs-creature below).

## Creature combat (blocked pairs)

When an attacking creature is **blocked** by exactly one creature, those two creatures **fight** in that combat step:

- Let the **attacker** be the attacking creature and the **blocker** be the blocking creature.
- If the **attacker’s power** is **greater than or equal to** the **blocker’s toughness**, the **blocker** is **destroyed** and put into its **owner’s graveyard**.
- Reciprocal damage (blocker’s power vs attacker’s toughness), **trample**, **first strike**, and **deathtouch** are **not specified** here; treat as TBD unless added to this file.

## Simultaneity

- All damage from this combat resolution (player life loss from unblocked attackers, and destruction from blocked combat as specified above) is applied **simultaneously** after blockers are fixed. No ordering is defined for “which creature dies first” beyond the stated destroy rule.

## Relationship to the rest of the game

- Combat occurs during the turn’s **Combat** stage; see the main [`README.md`](README.md) for turn order and zones.
