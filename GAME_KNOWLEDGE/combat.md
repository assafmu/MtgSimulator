# Combat (confirmed spec — not yet implemented)

This document defines how the **Combat** turn stage works. Until the engine follows these rules, behavior may still match the older simplified combat model.

## Overview

Combat resolves in this conceptual order:

1. The **attacking player** (the turn’s active player) **declares all attackers** in one step: any subset of eligible creatures they control.
2. If **no** creatures are declared as attackers, the **Combat** stage ends immediately (**no-op**): no blockers, no damage.
3. Otherwise, the **defending player** **declares all blockers** in one step: for each attacking creature, they may assign **at most one** creature they control to block that attacker. A given defending creature may block **at most one** attacker.
4. After blockers are fixed, **combat resolution** runs **once**, **simultaneously** (see below).

## Tapping

- A creature may be declared as an **attacker** only if it is **untapped**. A creature that is **already tapped** cannot be declared as an attacker.
- When a creature is declared as an **attacking** creature, it becomes **tapped** as part of that declaration.
- A creature may be declared as a **blocker** only if it is **untapped**.
- **Blocking does not tap** the blocker.

## Blocking constraints

- **One blocker per attacker**: each attacking creature can be blocked by **at most one** creature.
- **One attacker per blocker**: each blocking creature can be assigned to **at most one** attacking creature.

## Damage to the defending player

- Each **unblocked** attacking creature deals **combat damage** equal to its **power** to the **defending player’s life**.
- Blocked attackers do **not** deal this “unblocked” damage to the defending player’s life from this rule alone (see creature-vs-creature below).

## Creature combat (blocked pairs)

When an attacking creature is **blocked** by exactly one creature, the two **exchange combat** as follows. There is **no marked or tracked damage** on creatures: each creature either **survives** or is **destroyed** based on a **single** comparison per opposing creature.

Let the **attacker** be the attacking creature and the **blocker** be the blocking creature.

- If the **attacker’s power** is **greater than or equal to** the **blocker’s toughness**, the **blocker** is **destroyed** and put into its **owner’s graveyard**.
- If the **blocker’s power** is **greater than or equal to** the **attacker’s toughness**, the **attacker** is **destroyed** and put into its **owner’s graveyard**.
- Both checks apply **independently**: **both** creatures can be destroyed, **one**, or **neither**.

**Trample**, **first strike**, and **deathtouch** are **not specified** here; treat as TBD unless added to this file.

## Simultaneity

- Life loss from **unblocked** attackers and **destruction** of creatures in **blocked** pairs are all resolved **simultaneously** in one combat-resolution step. No ordering is defined for “which event happens first”; state updates should reflect the **final** outcome of that step.

## Relationship to the rest of the game

- Combat occurs during the turn’s **Combat** stage; see the main [`README.md`](README.md) for turn order and zones.
