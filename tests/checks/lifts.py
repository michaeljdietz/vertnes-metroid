"""Ride every lift both ways."""
from typing import NamedTuple

from harness.emulator import Button
from harness.game import DOWN, ON_LIFT, UP, Game
from harness.ram import IN_AREA, LIFT_STATUS, LIFT_Y, SAMUS_ACTION, SAMUS_X, SAMUS_Y
from harness.result import Result
from harness.rooms import AREA_BY_GAME_NUMBER, Area
from harness.screen import PictureChecker


class Ride(NamedTuple):
    start: Area
    x: int
    y: int
    button: Button
    end: Area


RIDES = (
    Ride(Area.BRINSTAR, 3, 2, Button.DOWN, Area.TOURIAN),
    Ride(Area.BRINSTAR, 22, 11, Button.DOWN, Area.NORFAIR),
    Ride(Area.BRINSTAR, 7, 18, Button.DOWN, Area.KRAID),
    Ride(Area.NORFAIR, 25, 22, Button.DOWN, Area.RIDLEY),
    Ride(Area.TOURIAN, 3, 4, Button.UP, Area.BRINSTAR),
    Ride(Area.NORFAIR, 22, 13, Button.UP, Area.BRINSTAR),
    Ride(Area.KRAID, 7, 20, Button.UP, Area.BRINSTAR),
    Ride(Area.RIDLEY, 25, 24, Button.UP, Area.NORFAIR),
)


def _ride(game, start, ride):
    checker = PictureChecker(game, f'lift-{ride.start.name}-{ride.end.name}')
    memory = game.memory
    game.warp_from(start, ride.start, ride.x, ride.y, shaft=True, direction=UP if ride.button == Button.UP else DOWN)
    game.run(2)
    memory[SAMUS_X], memory[SAMUS_Y] = 128, max(20, memory[LIFT_Y] - 20)
    for frame in range(900):
        game.stay_healthy()
        game.run(1, *([ride.button] if frame > 30 else []))
        if 30 < frame < 80 and memory[SAMUS_ACTION] != ON_LIFT and memory[LIFT_STATUS] == 1:
            memory[SAMUS_X] = 128                                   # keep her on the platform until it moves
        if game.tall_on:
            checker.check(game.camera())
    arrived = AREA_BY_GAME_NUMBER[memory[IN_AREA] & 15] == ride.end
    return arrived and checker.checked > 500 and not checker.wrong, checker


def check():
    game = Game()
    start = game.snapshot()
    right, pictures, details = 0, 0, []
    for ride in RIDES:
        passed, checker = _ride(game, start, ride)
        right += passed
        pictures += checker.checked
        if not passed:
            details += [f'{ride}: {checker.wrong} wrong pictures', *checker.details]
    return Result(right == len(RIDES), f'{right} of {len(RIDES)} rides right, {pictures} pictures', tuple(details))
