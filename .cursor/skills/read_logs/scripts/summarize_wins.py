#!/usr/bin/env python3
"""
Parse MtgSimulator sim_runner .log files and count wins per player index (0 vs 1).

Usage: summarize_wins.py <log_folder>

Only files matching sim_*.log are read (same stem pattern as sim_runner --output).
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

# Empty-deck loss: the active player who failed to draw loses.
_RE_EMPTY_DECK = re.compile(r"Player (\d+) tried to draw from empty deck")

# Current engine: unblocked combat damage to defending player.
_RE_UNBLOCKED = re.compile(
    r"unblocked attackers deal \d+ to player (\d+) \(life now (-?\d+)\)"
)

# Legacy pre-declared-combat logs: all active creatures hit opponent.
_RE_LEGACY_COMBAT = re.compile(
    r"creatures deal \d+ damage to player (\d+) \(life now (-?\d+)\)"
)


def winner_from_log(text: str) -> int | None:
    m = _RE_EMPTY_DECK.search(text)
    if m:
        return 1 - int(m.group(1))

    w: int | None = None
    for rx in (_RE_UNBLOCKED, _RE_LEGACY_COMBAT):
        for m in rx.finditer(text):
            life = int(m.group(2))
            if life <= 0:
                loser = int(m.group(1))
                w = 1 - loser
    return w


def main() -> None:
    if len(sys.argv) != 2:
        print("Usage: summarize_wins.py <log_folder>", file=sys.stderr)
        sys.exit(2)

    folder = Path(sys.argv[1])
    if not folder.is_dir():
        print(f"Not a directory: {folder}", file=sys.stderr)
        sys.exit(2)

    logs = sorted(folder.glob("sim_*.log"))
    wins: dict[int, int] = {0: 0, 1: 0}
    files_out: list[dict[str, object]] = []

    for lf in logs:
        body = lf.read_text(encoding="utf-8")
        w = winner_from_log(body)
        if w is None:
            files_out.append({"file": lf.name, "winner": None, "parse_error": True})
        else:
            wins[w] += 1
            files_out.append({"file": lf.name, "winner": w})

    out = {
        "log_folder": str(folder.resolve()),
        "games_parsed": len([f for f in files_out if f.get("winner") is not None]),
        "games_unparseable": len([f for f in files_out if f.get("parse_error")]),
        "wins_by_player_index": [
            {"player_index": 0, "wins": wins[0]},
            {"player_index": 1, "wins": wins[1]},
        ],
        "files": files_out,
    }
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
