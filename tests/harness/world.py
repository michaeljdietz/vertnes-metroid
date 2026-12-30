"""The world map: 32 x 32 screens, which area each belongs to, and which rooms are shafts."""
from functools import cache
from typing import NamedTuple

from .rooms import PRG, Area, load_room

MAP_SIZE = 32
ABOVE, BELOW = 0, 1             # the two sides of a screen that get extra lines
LIFT_ROOM = 1                   # room 1 is the lift shaft in every area
_MAP = PRG[0x253E:0x253E + MAP_SIZE * MAP_SIZE]


def room_number(x, y):
    """the room at this place of the map, or None"""
    if not (0 <= x < MAP_SIZE and 0 <= y < MAP_SIZE):
        return None
    number = _MAP[y * MAP_SIZE + x]
    return None if number == 0xFF else number


def room_at(area, x, y):
    return load_room(area, room_number(x, y))


_SHARED_LIFTS = {
    (3, 3): {Area.BRINSTAR, Area.TOURIAN},
    (22, 12): {Area.BRINSTAR, Area.NORFAIR},
    (7, 19): {Area.BRINSTAR, Area.KRAID},
    (25, 23): {Area.NORFAIR, Area.RIDLEY},
}


def _areas_at(x, y):
    """The areas that can be active while this screen is on view. The ROM has no such table: read off the map."""
    if (x, y) in _SHARED_LIFTS:
        return _SHARED_LIFTS[x, y]
    if y <= 2:
        return {Area.BRINSTAR}
    if (x == 1 and y <= 11 or x == 3 and 4 <= y <= 7 or 4 <= x <= 10 and y == 7
            or x == 10 and 8 <= y <= 11 or 2 <= x <= 9 and y == 11):
        return {Area.TOURIAN}
    if y <= 8:
        return {Area.BRINSTAR}
    if x <= 12:
        return {Area.BRINSTAR if y <= 15 or x == 6 and y <= 19 or (x, y) == (7, 18) else Area.KRAID}
    if x == 13 and y <= 12 or 18 <= x <= 22 and y in (9, 10) or 14 <= x <= 22 and y == 11:
        return {Area.BRINSTAR}
    return {Area.NORFAIR if y <= 22 or (x, y) in ((17, 23), (24, 23), (30, 23)) else Area.RIDLEY}


SCREENS = {
    area: {(x, y) for y in range(MAP_SIZE) for x in range(MAP_SIZE)
           if room_number(x, y) is not None and area in _areas_at(x, y)}
    for area in Area
}


def _walled_in(room):
    return not (room.open_left or room.open_right)


@cache
def is_shaft(area, number):
    """the room scrolls up and down"""
    room = load_room(area, number)
    return number == LIFT_ROOM or _walled_in(room) and (room.open_top or room.open_bottom)


@cache
def can_scroll_vertically(area, number):
    """a shaft, or a room that could be part of one: walls or doors on both sides"""
    room = load_room(area, number)
    return number == LIFT_ROOM or _walled_in(room) and bool(
        room.doors or room.open_top or room.open_bottom or room.is_solid_rock)


def neighbor_shown(area, x, y, side):
    """The screen above or below that is really visible from here, or None when rock goes on instead."""
    other = (x, y - 1 if side == ABOVE else y + 1)
    if other not in SCREENS[area]:
        return None
    here_number, other_number = room_number(x, y), room_number(*other)
    if LIFT_ROOM in (here_number, other_number):
        return other
    if not (can_scroll_vertically(area, here_number) and can_scroll_vertically(area, other_number)):
        return None
    here, there = load_room(area, here_number), load_room(area, other_number)
    # Open on either side of the border: the shaft goes on, or there is a hidden way through.
    passage = here.open_top or there.open_bottom if side == ABOVE else here.open_bottom or there.open_top
    return other if passage else None


class Run(NamedTuple):
    """a straight piece of map one can fly through without a door"""
    area: Area
    x: int
    y: int
    length: int
    shaft: bool

    @property
    def screens(self):
        if self.shaft:
            return {(self.x, self.y + i) for i in range(self.length)}
        return {(self.x + i, self.y) for i in range(self.length)}


def _runs_through(area, screens, connected, shaft):
    dx, dy = (0, 1) if shaft else (1, 0)
    remaining = set(screens)
    for start in sorted(screens, key=lambda p: p if shaft else (p[1], p[0])):
        if start not in remaining:
            continue
        end, length = start, 1
        while (following := (end[0] + dx, end[1] + dy)) in screens and connected(end, following):
            end, length = following, length + 1
        run = Run(area, *start, length, shaft)
        remaining -= run.screens
        yield run


def runs(area):
    """all shafts of an area, then all its corridors"""
    shafts = {p for p in SCREENS[area] if is_shaft(area, room_number(*p))}

    def closed(screen):
        room = room_at(area, *screen)
        return not (room.open_top or room.open_bottom or room.open_left or room.open_right or room.doors)

    corridors = {p for p in SCREENS[area] - shafts if not closed(p)}
    yield from _runs_through(
        area, shafts, lambda a, b: room_at(area, *a).open_bottom and room_at(area, *b).open_top, shaft=True)
    yield from _runs_through(area, corridors, lambda a, b: True, shaft=False)
