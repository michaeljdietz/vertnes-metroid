"""Reads the finished game's strips: the rows it shows above and below every map screen."""
from functools import cache
from typing import NamedTuple

import numpy as np

from .config import VERTICAL_ROM
from .rooms import COLUMNS, GAME_AREA_NUMBER
from .world import ABOVE, MAP_SIZE

_RUNTIME_BANK = 7
_SCREEN_NUMBERS, _STRIP_TABLE = 0x1000, 0x2400                      # offsets in the runtime bank, 1 KB per area
_STRIP_PALETTES = 0x3300                                            # offset in a strip bank
_IS_ROCK = 0x80


class Strip(NamedTuple):
    tiles: np.ndarray           # 8 x 32, top row first
    palettes: np.ndarray        # 8 x 32
    is_rock: bool               # made up by the transformer, not a real room

    def blocks(self, side):
        """as block rows, nearest the room first"""
        rows = [[(tuple(int(t) for t in self.tiles[y:y + 2, x:x + 2].ravel()), int(self.palettes[y, x]))
                 for x in range(0, 2 * COLUMNS, 2)] for y in range(0, 8, 2)]
        return rows[::-1] if side == ABOVE else rows


@cache
def _bank(number):
    start = 16 + number * 0x4000
    return VERTICAL_ROM.read_bytes()[start:start + 0x4000]


@cache
def read_strip(area, x, y, side):
    tables, area_offset = _bank(_RUNTIME_BANK), GAME_AREA_NUMBER[area] * 0x400
    screen = tables[_SCREEN_NUMBERS + area_offset + y * MAP_SIZE + x]
    entry = _STRIP_TABLE + area_offset + side * 0x200 + screen
    bank_byte, index = tables[entry], tables[entry + 0x100]
    bank = _bank(bank_byte & ~_IS_ROCK)
    tiles = np.frombuffer(bank, np.uint8, 256, index * 256).reshape(8, 32)
    palettes = np.frombuffer(bank, np.uint8, 64, _STRIP_PALETTES + index * 64).reshape(4, 16)
    return Strip(tiles, palettes.repeat(2, axis=0).repeat(2, axis=1), bool(bank_byte & _IS_ROCK))
