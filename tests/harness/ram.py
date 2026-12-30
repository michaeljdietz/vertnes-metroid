"""Where the game keeps things. Names follow the public Metroid disassemblies where they have one."""
import re

from .config import RUNTIME_HEADER

# --- zero page ---
GAME_MODE = 0x1D                # 0 = playing, 1 = title, menus, ending
MAIN_ROUTINE = 0x1E             # 3 = normal play
TITLE_ROUTINE = 0x1F
CURRENT_BANK = 0x23
SWITCH_PENDING = 0x24           # bank to switch to, plus 1
SPARE_ROUTINE = 0x28
FRAME_COUNT = 0x2D
RANDOM_1, RANDOM_2 = 0x2E, 0x2F
SCROLL_DIRECTION = 0x49         # 0 up, 1 down, 2 left, 3 right
MAP_Y, MAP_X = 0x4F, 0x50
DOOR_STATUS, DOOR_DELAY = 0x56, 0x59
DOOR_ON_NAMETABLE_3, DOOR_ON_NAMETABLE_0 = 0x6C, 0x6D
HEALTH_CHANGE_LOW, HEALTH_CHANGE_HIGH = 0x6E, 0x6F
SAMUS_BLINK = 0x70
IN_AREA = 0x74                  # low four bits: 0 Brinstar, 1 Norfair, 2 Kraid, 3 Tourian, 4 Ridley
MOTHER_BRAIN_STATUS, MOTHER_BRAIN_HITS = 0x98, 0x99
MIRRORING = 0xFA
SCROLL_Y, SCROLL_X = 0xFC, 0xFD
PPU_CONTROL = 0xFF

# --- Samus and other objects ---
HEALTH_LOW, HEALTH_HIGH = 0x106, 0x107
ESCAPE_TIMER_LOW, ESCAPE_TIMER_HIGH = 0x10A, 0x10B
MISSILES_SELECTED = 0x10E
SAMUS_ACTION = 0x300            # 0 standing, 1 running, 2 jumping, 3 morph ball, 5 pointing up, 9 on a lift
SAMUS_SPEED_Y, SAMUS_SPEED_X = 0x308, 0x309
SAMUS_HIT = 0x30A
SAMUS_NAMETABLE = 0x30C
SAMUS_Y, SAMUS_X = 0x30D, 0x30E
SAMUS_FRACTION_Y, SAMUS_FRACTION_X = 0x312, 0x313
SAMUS_ACCELERATION_Y, SAMUS_ACCELERATION_X = 0x314, 0x315
LIFT_STATUS, LIFT_NAMETABLE, LIFT_Y = 0x320, 0x32C, 0x32D
ITEM_TOUCHED = 0x748

# --- enemies: six slots of 16 bytes ---
ENEMY_SLOTS = range(6)
ENEMY_SLOT_SIZE = 16
ENEMY_Y, ENEMY_X = 0x400, 0x401
ENEMY_HITS_LEFT = 0x40B
ENEMY_STATUS = 0x6AF4           # 0 = slot is free
ENEMY_TYPE = 0x6B02

# --- cartridge RAM ---
ENERGY_TANKS = 0x6877
GEAR = 0x6878
MISSILES, MAX_MISSILES = 0x6879, 0x687A
KRAID_STATUE, RIDLEY_STATUE = 0x687B, 0x687C
UNIQUE_ITEMS = 0x6886

# --- code and tables in the ROM ---
AREA_START_X, AREA_START_Y = 0x95D7, 0x95D8
WALL_TESTS = (0xE7A2, 0xE7AD, 0xE880, 0xE88B)


def enemy(field, slot):
    return field + slot * ENEMY_SLOT_SIZE


def _runtime_symbols():
    text = RUNTIME_HEADER.read_text()
    return {name: int(value, 16) for name, value in re.findall(r'#define RT_(\w+) 0x(\w+)u', text)}


_symbols = _runtime_symbols()
TALL_ON = _symbols['TallOn']
ENEMY_MAP_X = _symbols['EnCellX']               # map screen each enemy belongs to: six x, then six y
ENEMY_MAP_Y = ENEMY_MAP_X + len(ENEMY_SLOTS)
