"""Works out what the added lines of the tall picture should show, and compares."""
from typing import NamedTuple

import numpy as np
from PIL import Image

from .config import OUTPUT
from .emulator import HEIGHT, WIDTH
from .ram import IN_AREA, MAP_X, MAP_Y, PPU_CONTROL, SCROLL_DIRECTION, SCROLL_X, SCROLL_Y
from .rooms import AREA_BY_GAME_NUMBER, Area, load_room, unpack_tiles
from .strips import read_strip
from .world import ABOVE, BELOW, SCREENS, neighbor_shown, room_number

BAND = 52                       # added lines above and below the original 240
STRIP_LINES = 64


class Camera(NamedTuple):
    """what part of the world a picture shows"""
    area: Area
    map_x: int
    map_y: int
    direction: int              # 0 up, 1 down, 2 left, 3 right
    scroll_x: int
    scroll_y: int
    nametable: int              # the room buffer at the top left

    @classmethod
    def of_picture(cls, zero_page):
        z = [int(value) for value in zero_page]
        return cls(AREA_BY_GAME_NUMBER[z[IN_AREA] & 15], z[MAP_X], z[MAP_Y], z[SCROLL_DIRECTION],
                   z[SCROLL_X], z[SCROLL_Y], z[PPU_CONTROL] & 1)

    @property
    def screen(self): return self.map_x, self.map_y

    @property
    def vertical(self): return self.direction < 2

    # The game's map position is the screen last entered. Going down or right that is the second one on view.
    @property
    def left(self): return self.map_x - (self.direction == 3 and self.scroll_x != 0)

    @property
    def top(self): return self.map_y - (self.direction == 1 and self.scroll_y != 0)


class Tiles(NamedTuple):
    """a piece of background: tile numbers and the palette of each tile"""
    tiles: np.ndarray
    palettes: np.ndarray

    @classmethod
    def of_nametable(cls, data):
        data = np.asarray(data, np.uint8)
        y, x = np.mgrid[0:30, 0:32]
        attributes = data[0x3C0:0x400].reshape(8, 8)[y >> 2, x >> 2]
        return cls(data[:0x3C0].reshape(30, 32), attributes >> ((y & 2) << 1 | x & 2) & 3)

    @classmethod
    def stack(cls, parts):
        return cls(np.vstack([p.tiles for p in parts]), np.vstack([p.palettes for p in parts]))

    def pixels(self, patterns, colors):
        """as color numbers; `colors` is the background palette, 4 x 4"""
        rows, columns = self.tiles.shape
        image = colors[self.palettes[:, :, None, None], patterns[self.tiles]]
        return image.transpose(0, 2, 1, 3).reshape(rows * 8, columns * 8)


def _strip(area, x, y, side):
    if (x, y) not in SCREENS[area]:
        raise LookupError(f'{area.name} has no screen {x},{y}')
    strip = read_strip(area, x, y, side)
    neighbor = neighbor_shown(area, x, y, side)
    if strip.is_rock != (neighbor is None):
        raise LookupError(f'{area.name} {x},{y}: wrong kind of strip')
    if neighbor is None:                                            # what rock looks like is the rock-fill check's job
        return strip
    room = load_room(area, room_number(*neighbor))
    rows = slice(-8, None) if side == ABOVE else slice(None, 8)
    return Tiles(room.tiles[rows], room.palettes[rows])


def expected_picture(emulator, camera, live_rooms):
    """The whole tall background. `live_rooms`: take the rooms from the game's memory, with their opened
    doors and shot blocks, instead of from the ROM."""
    patterns = unpack_tiles(emulator.chr[0x1000:])
    palette = (emulator.palette[:16] & 0x3F).reshape(4, 4).copy()
    palette[:, 0] = palette[0, 0]
    colors = emulator.same_color[palette]
    area, x, y = camera.area, camera.left, camera.top

    def rom_room(room_x, room_y):
        room = load_room(area, room_number(room_x, room_y))
        return Tiles(room.tiles, room.palettes)

    def live_room(buffer):
        return Tiles.of_nametable(emulator.room_buffers[buffer * 0x400:(buffer + 1) * 0x400])

    if camera.vertical:
        parts = [_strip(area, x, y, ABOVE)]
        count = 2 if camera.scroll_y else 1
        for i in range(count):
            parts.append(live_room(camera.nametable ^ i) if live_rooms else rom_room(x, y + i))
        parts.append(_strip(area, x, y + count - 1, BELOW))
        first_line = STRIP_LINES + camera.scroll_y - BAND
        return Tiles.stack(parts).pixels(patterns, colors)[first_line:first_line + HEIGHT]

    columns = [
        Tiles.stack([_strip(area, room_x, y, ABOVE), rom_room(room_x, y), _strip(area, room_x, y, BELOW)])
        .pixels(patterns, colors)
        for room_x in ((x, x + 1) if camera.scroll_x else (x,))
    ]
    first_line = STRIP_LINES - BAND
    return np.hstack(columns)[first_line:first_line + HEIGHT, camera.scroll_x:camera.scroll_x + WIDTH]


class PictureChecker:
    """Compares the added lines of every picture with the ones worked out from the map."""
    _DETAILS = 5

    def __init__(self, emulator, name, live_rooms=True):
        self._emulator, self._name, self._live_rooms = emulator, name, live_rooms
        self.checked = 0
        self.wrong = 0
        self.details = []

    def check(self, camera):
        self.checked += 1
        shown = self._emulator.background()
        try:
            expected = expected_picture(self._emulator, camera, self._live_rooms)
        except LookupError as reason:                               # a place that should not exist is wrong, too
            self._report(camera, reason)
            return
        different = shown != expected
        above, below = int(different[:BAND].sum()), int(different[-BAND:].sum())
        if above or below:
            self._report(camera, f'{above} pixels above, {below} below', expected)

    def _report(self, camera, reason, expected=None):
        self.wrong += 1
        if self.wrong > self._DETAILS:
            return
        self.details.append(f'{self._name}, picture {self.checked}, {camera}: {reason}')
        if expected is not None:
            OUTPUT.mkdir(parents=True, exist_ok=True)
            both = np.hstack([self._emulator.background(), expected])
            Image.fromarray(self._emulator.rgb[both]).save(OUTPUT / f'{self._name}-{self.wrong}-shown-expected.png')
