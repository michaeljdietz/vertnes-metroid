"""Reads Metroid's rooms straight from the original ROM.

A room is 15 rows of 16 blocks. A block is 2 x 2 background tiles and one palette, written here as
((top left, top right, bottom left, bottom right), palette).
"""
from dataclasses import dataclass
from enum import IntEnum
from functools import cache, cached_property

import numpy as np

from .config import ORIGINAL_ROM

ROWS, COLUMNS = 15, 16
EMPTY_TILE = 0xFF
LEFT, RIGHT = -1, 1
FIXED_BANK = 7


class Area(IntEnum):
    """An area and the ROM bank it lives in."""
    BRINSTAR = 1
    NORFAIR = 2
    TOURIAN = 3
    KRAID = 4
    RIDLEY = 5


# The game counts the areas in another order than their banks.
GAME_AREA_NUMBER = {Area.BRINSTAR: 0, Area.NORFAIR: 1, Area.KRAID: 2, Area.TOURIAN: 3, Area.RIDLEY: 4}
AREA_BY_GAME_NUMBER = {number: area for area, number in GAME_AREA_NUMBER.items()}

PRG = ORIGINAL_ROM.read_bytes()[16:]


def read(bank, address):
    return PRG[(bank if address < 0xC000 else FIXED_BANK) * 0x4000 + (address & 0x3FFF)]


def read_word(bank, address):
    return read(bank, address) | read(bank, address + 1) << 8


# --- pointer table at the start of each area's bank ---
def _special_items_pointer(area): return read_word(area, 0x9598)
def _room_pointers(area): return read_word(area, 0x959A)
def _structure_pointers(area): return read_word(area, 0x959C)
def _block_table(area): return read_word(area, 0x959E)


def room_count(area):
    return (_structure_pointers(area) - _room_pointers(area)) // 2


def is_empty(block):
    return all(tile == EMPTY_TILE for tile in block[0])


@dataclass(frozen=True)
class Room:
    tiles: np.ndarray           # 30 x 32 tile numbers
    palettes: np.ndarray        # 30 x 32 palette numbers
    doors: frozenset            # of LEFT, RIGHT

    @cached_property
    def blocks(self):
        def block(y, x):
            tiles = tuple(int(t) for t in self.tiles[2 * y:2 * y + 2, 2 * x:2 * x + 2].ravel())
            return tiles, int(self.palettes[2 * y, 2 * x])
        return [[block(y, x) for x in range(COLUMNS)] for y in range(ROWS)]

    @cached_property
    def open_top(self): return any(is_empty(block) for block in self.blocks[0])

    @cached_property
    def open_bottom(self): return any(is_empty(block) for block in self.blocks[-1])

    # A gap at the very top or bottom of a side wall is no way out.
    @cached_property
    def open_left(self): return any(is_empty(row[0]) for row in self.blocks[2:13])

    @cached_property
    def open_right(self): return any(is_empty(row[-1]) for row in self.blocks[2:13])

    @cached_property
    def is_solid_rock(self): return not any(is_empty(block) for row in self.blocks for block in row)


@cache
def load_room(area, number):
    tiles = np.full((2 * ROWS, 2 * COLUMNS), EMPTY_TILE, np.uint8)
    address = read_word(area, _room_pointers(area) + 2 * number)
    room_palette = read(area, address)
    palettes = np.full_like(tiles, room_palette & 3)
    address += 1

    # Objects: position, structure number, palette. $FD ends the list, $FF ends the room.
    while (position := read(area, address)) not in (0xFD, 0xFF):
        if position == 0xFE:                                        # filler
            address += 1
            continue
        structure = read_word(area, _structure_pointers(area) + 2 * read(area, address + 1))
        palette = read(area, address + 2)
        _place_structure(area, tiles, palettes, position, structure, None if palette == room_palette else palette & 3)
        address += 3
    doors = _read_doors(area, address + 1) if position == 0xFD else frozenset()
    return Room(tiles, palettes, doors)


def _place_structure(area, tiles, palettes, position, structure, palette):
    """A structure is a list of rows: (indent, length) byte and that many block numbers, up to $FF."""
    top, left = position >> 4, position & 15
    while (header := read(area, structure)) != 0xFF:
        length = header & 15 or 16
        # The game's pointer runs on into the next row when the indent goes past the right edge.
        row, column = divmod(top * COLUMNS + left + (header >> 4), COLUMNS)
        for i in range(min(length, COLUMNS - column) if row < ROWS else 0):
            number = read(area, structure + 1 + i) * 4
            block = [read(area, _block_table(area) + (number + k & 0xFF)) for k in range(4)]
            y, x = 2 * row, 2 * (column + i)
            tiles[y:y + 2, x:x + 2] = np.reshape(block, (2, 2))
            if palette is not None:
                palettes[y:y + 2, x:x + 2] = palette
        structure += 1 + length
        top += 1


_ENTRY_SIZE = {1: 3, 7: 3, 2: 2, 4: 2, 6: 1}                        # enemies, doors, lifts, statues


def _read_doors(area, address):
    doors = set()
    while (kind := read(area, address)) != 0xFF and kind & 15 in _ENTRY_SIZE:
        if kind & 15 == 2:
            doors.add(RIGHT if read(area, address + 1) >> 4 == 0xA else LEFT)
        address += _ENTRY_SIZE[kind & 15]
    return frozenset(doors)


_ITEM_SIZE = {1: 3, 2: 3, 3: 1, 4: 2, 5: 1, 6: 1, 7: 1, 8: 2, 9: 2, 10: 1, 11: 1}
ITEM_POWER_UP, ITEM_DOOR = 2, 9


def special_items(area):
    """things placed on the map instead of in a room, as (x, y, [(kind, *data), ...])"""
    result = []
    row = _special_items_pointer(area)
    while 0x8000 <= row < 0xFFFF:
        y, next_row, entry = read(area, row), read_word(area, row + 1), row + 3
        while True:
            x, size = read(area, entry), read(area, entry + 1)
            things, address = [], entry + 2
            while kind := read(area, address) & 15:
                length = _ITEM_SIZE.get(kind, 1)
                things.append((kind, *(read(area, address + i) for i in range(1, length))))
                address += length
            result.append((x, y, things))
            if size == 0xFF:
                break
            entry += size
        row = next_row
    return result


# --- graphics ---
_AREA_START_CODE = {
    Area.BRINSTAR: 0xC552, Area.NORFAIR: 0xC583, Area.TOURIAN: 0xC590, Area.KRAID: 0xC5B6, Area.RIDLEY: 0xC5C3,
}
_JSR, _JMP, _LDY = 0x20, 0x4C, 0xA0


def _graphics_loader(area):
    """The area's start code calls a run of  LDY #n / JSR LoadGraphics  that ends in a JMP."""
    for address in range(_AREA_START_CODE[area], _AREA_START_CODE[area] + 0x30):
        target = read_word(FIXED_BANK, address + 1)
        if (read(FIXED_BANK, address) in (_JSR, _JMP) and 0xC604 <= target < 0xC6D6
                and read(FIXED_BANK, target) == _LDY and read(FIXED_BANK, target + 2) == _JSR):
            return target
    raise ValueError(f'no graphics loader for {area.name}')


def unpack_tiles(pattern_table):
    """4096 bytes of NES tiles as 256 x 8 x 8 color numbers"""
    planes = np.frombuffer(bytes(pattern_table), np.uint8).reshape(256, 2, 8)
    bits = np.unpackbits(planes, axis=2).reshape(256, 2, 8, 8)
    return bits[:, 0] + 2 * bits[:, 1]


@cache
def background_tiles(area):
    pattern_memory = bytearray(0x2000)
    address = _graphics_loader(area)
    while True:
        entry = 0xC6E0 + 7 * read(FIXED_BANK, address + 1)
        bank = read(FIXED_BANK, entry)
        source, target, size = (read_word(FIXED_BANK, entry + i) for i in (1, 3, 5))
        for i in range(size):
            pattern_memory[target + i] = read(bank, source + i)
        if read(FIXED_BANK, address + 2) == _JMP:
            return unpack_tiles(pattern_memory[0x1000:])
        address += 5
