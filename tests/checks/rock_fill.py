"""Every strip above and below a map screen: is it the right room, or rock that follows the rules?"""
from collections import Counter

from harness.result import Result
from harness.rock import expected_strip, habits
from harness.rooms import is_empty
from harness.strips import read_strip
from harness.world import ABOVE, BELOW, SCREENS, neighbor_shown, room_at


def problems_in_rock(area, own_blocks, edge, strip):
    """What a player would notice. `edge` is the room's outermost row, `strip` the rows beyond it."""
    lava = habits(area).lava
    for old, *column in zip(edge, *strip, strict=True):
        if is_empty(old):
            if not all(is_empty(block) for block in column):
                yield 'opening closed'
        elif any(is_empty(block) for block in column):
            yield 'black hole in rock'
        if old in lava and any(block != old for block in column):
            yield 'lava broken'
        if old not in lava and any(block in lava for block in column):
            yield 'lava in rock'
    if any(block not in own_blocks for row in strip for block in row):
        yield 'block from another area'
    varied = len({block for block in edge if block not in lava}) > 3 and not any(is_empty(block) for block in edge)
    if varied and all(row == strip[0] for row in strip):
        yield 'same row repeated'


def check():
    found, details, strips = Counter(), [], 0
    for area, screens in SCREENS.items():
        own_blocks = {block for screen in screens for row in room_at(area, *screen).blocks for block in row}
        for x, y in sorted(screens):
            for side in (ABOVE, BELOW):
                strips += 1
                neighbor = neighbor_shown(area, x, y, side)
                strip = read_strip(area, x, y, side)
                blocks = strip.blocks(side)
                problems = []
                if strip.is_rock != (neighbor is None):
                    problems.append('rock instead of a room, or the reverse')
                elif blocks != [list(row) for row in expected_strip(area, x, y, side, neighbor)]:
                    problems.append('not what the rules give')
                if strip.is_rock:
                    edge = room_at(area, x, y).blocks[0 if side == ABOVE else -1]
                    problems += problems_in_rock(area, own_blocks, edge, blocks)
                found.update(problems)
                details += [f'{area.name} {x},{y} side {side}: {problem}' for problem in problems]
    return Result(not found, f'{strips} strips, {sum(found.values())} problems', tuple(details))
