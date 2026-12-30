"""Fight every boss in both games with the same buttons: the game must do exactly the same."""
from typing import NamedTuple

from harness.compare import first_difference, play_both
from harness.emulator import Button
from harness.game import Game
from harness.ram import (
    DOOR_ON_NAMETABLE_0,
    DOOR_ON_NAMETABLE_3,
    ENEMY_STATUS,
    ENEMY_X,
    ENEMY_Y,
    ESCAPE_TIMER_HIGH,
    ESCAPE_TIMER_LOW,
    GAME_MODE,
    GEAR,
    KRAID_STATUE,
    MAIN_ROUTINE,
    MAP_X,
    MAP_Y,
    MAX_MISSILES,
    MISSILES,
    MISSILES_SELECTED,
    MOTHER_BRAIN_STATUS,
    RANDOM_1,
    RIDLEY_STATUE,
    SAMUS_ACTION,
    SAMUS_X,
    SAMUS_Y,
    SCROLL_X,
    SCROLL_Y,
    enemy,
)
from harness.result import Result
from harness.rooms import Area
from harness.screen import PictureChecker

_ALL_GEAR = 0xFF
_OBSERVED = (
    MAP_X, MAP_Y, SCROLL_X, SCROLL_Y, SAMUS_X, SAMUS_Y, SAMUS_ACTION, MAIN_ROUTINE, GAME_MODE, MOTHER_BRAIN_STATUS,
    KRAID_STATUE, RIDLEY_STATUE, ESCAPE_TIMER_HIGH, ESCAPE_TIMER_LOW, RANDOM_1,
    *(enemy(field, slot) for field in (ENEMY_Y, ENEMY_X, ENEMY_STATUS) for slot in range(12)),
)


class Fight(NamedTuple):
    area: Area
    map_x: int
    map_y: int
    samus_x: int
    samus_y: int
    frames: int


FIGHTS = {
    'Kraid': Fight(Area.KRAID, 8, 29, 56, 120, 2600),
    'Ridley': Fight(Area.RIDLEY, 17, 29, 56, 120, 2600),
    'Mother Brain': Fight(Area.TOURIAN, 5, 11, 60, 120, 4200),
}


def buttons_against_kraid_and_ridley(frame, samus_x):
    """jump and shoot from the left side of the room, never far from the wall"""
    if frame % 64 < 22:
        yield Button.A
    if frame % 8 < 4:
        yield Button.B
    if samus_x > 90:
        if frame % 90 < 20:
            yield Button.LEFT
    elif frame % 90 < 6:
        yield Button.RIGHT


def in_front_of_mother_brain(memory):
    return memory[MAP_X] == 2 and memory[SCROLL_X] < 8


def attack_mother_brain(game, frame, height):
    """run left through the Zebetites, then stand still and shoot"""
    memory = game.memory
    memory[DOOR_ON_NAMETABLE_3] = memory[DOOR_ON_NAMETABLE_0] = 0
    game.hold_height(height)
    arrived = in_front_of_mother_brain(memory)
    if arrived:
        memory[SAMUS_X] = 150
    game.keep_running()
    buttons = [Button.LEFT] if not arrived or frame % 30 < 2 else []
    return buttons + ([Button.B] if frame % 10 < 5 else [])


def _fight(rom, name):
    fight = FIGHTS[name]
    game = Game(rom, through_walls=name == 'Mother Brain')
    memory, checker = game.memory, PictureChecker(game, f'boss-{name}')
    game.warp(fight.area, fight.map_x, fight.map_y, shaft=False)
    memory[GEAR] = _ALL_GEAR
    memory[SAMUS_X], memory[SAMUS_Y] = fight.samus_x, fight.samus_y
    game.never_slow_down()
    game.same_random_numbers()

    states = []
    for frame in range(fight.frames):
        game.stay_healthy()
        memory[MISSILES] = memory[MAX_MISSILES] = 200
        memory[MISSILES_SELECTED] = 1
        if name == 'Mother Brain':
            buttons = attack_mother_brain(game, frame, height=88 if frame % 700 < 350 else 120)
        else:
            buttons = buttons_against_kraid_and_ridley(frame, memory[SAMUS_X])
        game.run(1, *buttons)
        states.append(tuple(memory[address] for address in _OBSERVED))
        if game.tall_on:
            checker.check(game.camera())
    return states, checker


def check(name):
    (original, _), (vertical, checker) = play_both(lambda rom: _fight(rom, name))
    difference = first_difference(original, vertical)
    return Result(
        not difference and not checker.wrong and checker.checked > 0,
        f'{len(original)} frames, game state {"DIFFERS" if difference else "identical"}, {checker.wrong} wrong pictures',
        tuple(filter(None, [difference, *checker.details])))
