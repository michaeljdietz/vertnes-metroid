"""How rock goes on above and below a corridor: a second, independent version of the rules in the transformer.

The program and this file were written from the same description. The rock-fill check compares what
they make, so a slip in either one shows up.
"""
from collections import Counter
from dataclasses import dataclass
from functools import cache

import numpy as np

from .rooms import COLUMNS, EMPTY_TILE, RIGHT, ROWS, background_tiles, is_empty, load_room, room_count
from .world import ABOVE, SCREENS, room_number

STRIP_ROWS = 4                  # block rows stored above and below every screen
_MAX_WEIGHT = 12                # keeps very common pairs from drowning out the others
_MIN_USES = 6                   # rarer blocks are decoration


@dataclass(frozen=True)
class Habits:
    """which blocks an area uses, and how they sit next to each other in its real rooms"""
    on_top_of: Counter          # (upper, lower) -> how often
    beside: Counter             # (left, right) -> how often
    lava: frozenset
    rock: tuple                 # blocks good for filling


def _is_flat_color(area, block):
    """one color nearly everywhere, hardly any background"""
    if EMPTY_TILE in block[0]:
        return False
    colors = np.bincount(np.concatenate([background_tiles(area)[t].ravel() for t in block[0]]), minlength=4)
    return colors[1:].max() / colors.sum() > .70 and colors[0] / colors.sum() < .12


def _is_dense(area, block):
    return all((background_tiles(area)[t] != 0).mean() > .12 for t in block[0])


@cache
def habits(area):
    uses, on_top_of, beside, bottom_rows, door_frames = Counter(), Counter(), Counter(), Counter(), set()
    for number in sorted({room_number(*screen) for screen in SCREENS[area]}):
        room = load_room(area, number)
        blocks = room.blocks
        for y in range(ROWS):
            for x in range(COLUMNS):
                uses[blocks[y][x]] += 1
                if y + 1 < ROWS:
                    on_top_of[blocks[y][x], blocks[y + 1][x]] += 1
                if x + 1 < COLUMNS:
                    beside[blocks[y][x], blocks[y][x + 1]] += 1
        bottom_rows.update(block for block, count in Counter(blocks[-1]).items() if count >= 5)
        for side in room.doors:
            door_frames |= {blocks[y][-1 if side == RIGHT else 0] for y in (5, 6, 7)}

    # Lava: a flat color along the bottom of a room that is never stacked.
    lava = frozenset(b for b in bottom_rows if _is_flat_color(area, b) and not on_top_of[b, b])
    # Candidates are tried in the order in which the area's rooms first use them.
    in_order = dict.fromkeys(block for number in range(room_count(area))
                             for row in load_room(area, number).blocks for block in row)
    rock = tuple(b for b in in_order
                 if uses[b] >= _MIN_USES and EMPTY_TILE not in b[0] and b not in lava
                 and b not in door_frames and _is_dense(area, b))
    return Habits(on_top_of, beside, lava, rock)


def _plain_wall(area, room):
    """the stackable block this room uses most"""
    known = habits(area)

    def score(block):
        stacked = known.on_top_of[block, block]
        return stacked and sum(row.count(block) for row in room.blocks) * 1000 + stacked

    return max(known.rock, key=score)


def continue_rock(area, number, side):
    """the block rows beyond this room's ceiling or floor, nearest first"""
    room, known = load_room(area, number), habits(area)
    edge = room.blocks[0 if side == ABOVE else -1]
    if any(is_empty(block) for block in edge):                      # an opening: every column goes straight on
        return [list(edge) for _ in range(STRIP_ROWS)]

    nearby = {block for row in (room.blocks[:4] if side == ABOVE else room.blocks[-4:]) for block in row}
    local_rock = [block for block in known.rock if block in nearby]
    wall = _plain_wall(area, room)
    seed = (number * 37 + side * 11 + area * 5 + 1) & 0xFF

    def fits(new, old):
        pair = (new, old) if side == ABOVE else (old, new)
        return min(known.on_top_of[pair], _MAX_WEIGHT)

    rows, previous = [], edge
    for _ in range(STRIP_ROWS):
        row = []
        for x in range(COLUMNS):
            old = previous[x]
            if old in known.lava:
                row.append(old)
                continue
            left = row[-1] if row and row[-1] in known.rock else None
            choices = (
                [(b, fits(b, old) * (min(known.beside[left, b], _MAX_WEIGHT) if left else 1)) for b in local_rock],
                [(b, fits(b, old)) for b in local_rock],
                [(b, fits(b, old)) for b in known.rock],
            )
            weighted = next((c for c in choices if any(weight for _, weight in c)), None)
            if weighted is None:
                row.append(wall)
                continue
            seed = (seed * 5 + 0x33) & 0xFF                         # the same small random numbers on every run
            pick = seed * sum(weight for _, weight in weighted) >> 8
            for block, weight in weighted:
                pick -= weight
                if pick < 0:
                    row.append(block)
                    break
        rows.append(row)
        previous = row
    return rows


def expected_strip(area, x, y, side, neighbor):
    """The block rows above or below a map screen, nearest first. `neighbor` as from world.neighbor_shown."""
    if neighbor is None:
        return continue_rock(area, room_number(x, y), side)
    blocks = load_room(area, room_number(*neighbor)).blocks
    return blocks[:-STRIP_ROWS - 1:-1] if side == ABOVE else blocks[:STRIP_ROWS]
