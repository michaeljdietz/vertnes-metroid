"""Follows every enemy and reports the ones that appear or vanish in plain view."""
from typing import NamedTuple

from .ram import (
    ENEMY_MAP_X,
    ENEMY_MAP_Y,
    ENEMY_SLOTS,
    ENEMY_STATUS,
    ENEMY_TYPE,
    ENEMY_X,
    ENEMY_Y,
    enemy,
)
from .screen import BAND

_MARGIN = 28                    # closer to the edge an enemy may well be coming or going
_NEAR = 22                      # a sprite tile this close belongs to the enemy


class Enemy(NamedTuple):
    x: int                      # on the tall picture; may be outside
    y: int
    drawn: bool
    type: int
    status: int
    rows_away: int              # 0 = in the topmost room on view

    @property
    def in_plain_view(self):
        return _MARGIN < self.x < 256 - _MARGIN and _MARGIN <= self.y < 344 - _MARGIN


class Sighting(NamedTuple):
    what: str                   # 'appeared', 'faded in' or 'vanished'
    enemy: Enemy
    camera: tuple


def _is_status_display(sprite):
    """energy and missile count at the top left"""
    x, y, tile = sprite
    return x < 72 and 12 <= y <= 40 and tile & 0xF0 in (0x50, 0x60, 0xA0) and (tile >= 0x5C or tile in (0x58, 0x59))


class EnemyWatcher:
    def __init__(self, game):
        self._game = game
        self._before = None

    def lose_track(self):
        """after a cut in the picture"""
        self._before = None

    def look(self, camera):
        """Compare with the picture before. Returns the sightings."""
        now, before = self._enemies(camera), self._before
        self._before = now
        if before is None:
            return []
        sightings = []
        for slot, seen in now.items():
            if seen.drawn and seen.in_plain_view:
                if slot not in before:
                    sightings.append(Sighting('appeared', seen, camera))
                elif not before[slot].drawn:
                    sightings.append(Sighting('faded in', seen, camera))
        sightings += [Sighting('vanished', seen, camera) for slot, seen in before.items()
                      if slot not in now and seen.drawn and seen.in_plain_view]
        return sightings

    def _enemies(self, camera):
        memory = self._game.memory
        sprites = [s for s in self._game.sprites() if not _is_status_display(s)]
        result = {}
        for slot in ENEMY_SLOTS:
            status = memory[enemy(ENEMY_STATUS, slot)]
            if status == 0:
                continue
            rows_away = memory[ENEMY_MAP_Y + slot] - camera.top
            x = memory[enemy(ENEMY_X, slot)] + (memory[ENEMY_MAP_X + slot] - camera.left) * 256 - camera.scroll_x
            y = memory[enemy(ENEMY_Y, slot)] + rows_away * 240 - camera.scroll_y + BAND
            drawn = any(abs(sx + 4 - x) <= _NEAR and abs(sy + 4 - y) <= _NEAR for sx, sy, _ in sprites)
            result[slot] = Enemy(x, y, drawn, memory[enemy(ENEMY_TYPE, slot)], status, rows_away)
        return result
