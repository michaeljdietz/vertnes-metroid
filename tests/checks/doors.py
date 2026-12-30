"""Shoot open and walk through every door, and check each picture on the way."""
from collections import Counter

from harness.emulator import Button
from harness.enemies import EnemyWatcher
from harness.game import Game
from harness.ram import (
    DOOR_STATUS,
    GEAR,
    MAX_MISSILES,
    MISSILES,
    MISSILES_SELECTED,
    SAMUS_X,
    SAMUS_Y,
)
from harness.result import Result
from harness.rooms import LEFT, RIGHT
from harness.screen import PictureChecker
from harness.world import SCREENS, is_shaft, room_at, room_number

_LONG_BEAM = 0x04
_FRAMES_AFTER_DOOR = 60


def _doors(area):
    for x, y in sorted(SCREENS[area]):
        for side in (LEFT, RIGHT):
            if side in room_at(area, x, y).doors and (x + side, y) in SCREENS[area]:
                yield x, y, side


def _walk_through(game, side, checker, watcher):
    """True once the door has opened and closed again behind Samus"""
    memory = game.memory
    ahead = Button.RIGHT if side == RIGHT else Button.LEFT
    opened, frames_since, sightings = False, 0, []
    for frame in range(900):
        game.stay_healthy()
        memory[MISSILES_SELECTED], memory[MISSILES] = 1, 99
        shoot = frame % 12 < 6 and memory[DOOR_STATUS] == 0
        game.run(1, ahead, *([Button.B] if shoot else []))
        if not game.tall_on:
            watcher.lose_track()
            continue
        camera = game.camera()
        checker.check(camera)
        sightings += watcher.look(camera)
        if memory[DOOR_STATUS]:
            opened = True
        elif opened:
            frames_since += 1
            if frames_since > _FRAMES_AFTER_DOOR:
                break
    return opened, sightings


def check(*areas):
    game = Game()
    checker = PictureChecker(game, 'doors')
    start = game.snapshot()
    doors, passed_through, stuck, sightings = 0, 0, [], Counter()
    for area in areas:
        for x, y, side in _doors(area):
            game.warp_from(start, area, x, y, is_shaft(area, room_number(x, y)))
            memory = game.memory
            memory[GEAR], memory[MISSILES], memory[MAX_MISSILES] = _LONG_BEAM, 99, 99
            memory[SAMUS_Y], memory[SAMUS_X] = 112, 208 if side == RIGHT else 48
            game.run(2)
            opened, seen = _walk_through(game, side, checker, EnemyWatcher(game))
            doors += 1
            passed_through += opened
            sightings.update(s.what for s in seen if s.what != 'faded in')
            if not opened:
                stuck.append(f'{area.name} {x},{y}: door on the {"right" if side == RIGHT else "left"} not opened')
    return Result(
        passed_through >= .9 * doors > 0 and not checker.wrong,
        f'{passed_through} of {doors} doors walked through, {checker.checked} pictures, {checker.wrong} wrong',
        tuple(checker.details + stuck))
