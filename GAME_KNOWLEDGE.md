# Game Knowledge (Confirmed): Two-Player Turn-Based Card Game

This document captures **only confirmed game rules** for the simulator. Anything not explicitly stated here is **not yet specified** and should not be assumed.

## Game structure

- **Players**: 2
- **Turn-based**: players alternate taking turns.

## Turn stages

Each turn has the following stages, in order:

1. **Untap**
2. **Upkeep**
3. **Draw**
4. **Main Phase 1**
5. **Combat**
6. **Main Phase 2**
7. **End-of-turn**

Stage behavior:

- **Upkeep**: does nothing unless stated otherwise (card effects may reference this stage).
- **End-of-turn**: does nothing unless stated otherwise (card effects may reference this stage).

## Card types

Each card in a player’s deck is either:

- **Land**
- **Spell**

### Lands

- A land card, when in play, **generates 1 mana**.

### Spells

- Spells **cost mana** to play.
- Spells are either:
  - **Permanent**
  - **Sorcery**

#### Sorceries

- A sorcery has a **one-time effect**, depending on the card.
- After a sorcery is played, it is placed in the player’s **graveyard**.
- A sorcery is **not in play** after resolution.

#### Permanents

- A permanent becomes **“in play”** when played.
- Permanents can have **persistent effects**.
- **Creatures** are an example of a permanent (more permanent subtypes may be added later).

##### Creatures

Creature cards have two additional stats:

- **Power**
- **Toughness**

Example creature definition (for now):

- A creature can cost **X** mana and have **X power / X toughness**.
- Toughness exists as a stat, but it is **unused for now**.

## Playing cards during the turn

### Playing lands

- During a player’s **main phase**, the player may play a land card from hand.
- When played, the land becomes **in play**.
- A player can play **at most one land per turn total** (across both Main Phase 1 and Main Phase 2).

### Playing spells

- During a player’s **main phases**, the player may play spells from hand.
- A player may play **any number of spells** during their main phases, as long as they have **enough total mana**.

## Zones and setup

### Decks

- Each player starts with their own **custom deck**.
- Before play begins, each player’s deck is **shuffled**.

### Opening hand

- After shuffling, each player draws **7 cards**.

### Draw phase

- During the draw phase, the current player draws **1 card**.
- If a player needs to draw from an empty deck, the game ends.

### Graveyard

- Sorcery cards that are played are moved to their owner’s **graveyard**.

## Combat (simple rules)

- During the **Combat** phase, each creature a player has in play deals damage to the opposing player equal to that creature’s **power**.
- No additional combat sub-rules are specified yet in this simplified version.

## Life and game end

- Each player starts with **20 life**.
- The game ends when either:
  1. A player’s life reaches **0**.
  2. A player must draw a card from an **empty deck**.

## Not yet specified (TBD)

The following are intentionally unspecified so far:

- **Mulligan rules** (if any)
- **Additional combat rules** (attack/block declarations, damage assignment details, summoning sickness, etc.)
- **Draw resolution details** when a player loses by empty-deck draw (timing and winner assignment specifics)
- **Stack / priority / instant-speed play** (if any)
- **Detailed card effects** (specific sorceries/permanents and how they resolve)

## Mana and land tapping

- A land must be **tapped** to generate mana.
- Lands come into play **untapped**.
- During the **Untap** stage, lands untap.
- Each player has a **mana pool** representing currently available mana.
- The mana pool resets to **0 between phases**.
- Tapping lands adds mana to the mana pool.
- Casting spells removes mana from the mana pool.
- Example: to cast a spell costing 3 mana, the player taps 3 lands to add 3 mana, then spends that 3 mana to cast the spell.

