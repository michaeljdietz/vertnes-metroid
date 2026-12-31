"""Last hit on Ridley and Mother Brain, the escape and the credits, side by side with the original."""
import zlib

import numpy as np
from harness.compare import first_difference, judge_differences, play_both
from harness.emulator import Button
from harness.game import STANDING, UP, Game
from harness.ram import (
    ENEMY_HITS_LEFT,
    ESCAPE_TIMER_HIGH,
    ESCAPE_TIMER_LOW,
    GAME_MODE,
    GEAR,
    KRAID_STATUE,
    LIFT_NAMETABLE,
    LIFT_Y,
    MAIN_ROUTINE,
    MAP_X,
    MAP_Y,
    MAX_MISSILES,
    MIRRORING,
    MISSILES,
    MISSILES_SELECTED,
    MOTHER_BRAIN_HITS,
    MOTHER_BRAIN_STATUS,
    RIDLEY_STATUE,
    SAMUS_ACTION,
    SAMUS_NAMETABLE,
    SAMUS_X,
    SAMUS_Y,
    SCROLL_DIRECTION,
    SCROLL_X,
    SCROLL_Y,
    TITLE_ROUTINE,
)
from harness.result import Result
from harness.rooms import Area
from harness.screen import BAND, PictureChecker

from checks.bosses import attack_mother_brain

_OBSERVED = (
    GAME_MODE, MAIN_ROUTINE, MAP_X, MAP_Y, SCROLL_Y, SCROLL_X, MOTHER_BRAIN_STATUS, ESCAPE_TIMER_HIGH, ESCAPE_TIMER_LOW,
    SAMUS_Y, SAMUS_X, SAMUS_ACTION, TITLE_ROUTINE,
)
_NO_TIMER = 0xFF
_TOP_OF_SHAFT = 3, 64            # map row and scroll


class Finale:
    """Every step returns whether it got where it should."""

    def __init__(self, rom):
        self.game = Game(rom, through_walls=True)
        self.memory = self.game.memory
        self.checker = PictureChecker(self.game, 'ending')
        self.states = []
        self.ending_pictures = {}                                   # step -> the original 240 lines, packed
        self.on_picture = lambda: None                              # called after every picture
        self.game.never_slow_down()

    def play(self):
        return (self._kill_ridley() and self._kill_mother_brain() and self._run_to_the_shaft()
                and self._climb_the_shaft() and self._ride_up_and_watch_the_ending())

    def _record(self):
        self.states.append(tuple(self.memory[address] for address in _OBSERVED))
        # The mode in the vertical game's zero_page belongs to this picture; memory may be one ahead.
        still_in_play = self.game.is_vertical and self.game.zero_page[GAME_MODE] == 0
        if self.memory[GAME_MODE] and not still_in_play:
            shown = self.game.picture()[BAND:-BAND]
            self.ending_pictures[len(self.states)] = zlib.compress(shown.tobytes(), 1)
        elif self.game.tall_on:
            self.checker.check(self.game.camera())
        self.on_picture()

    def _kill_ridley(self):
        game, memory = self.game, self.memory
        game.warp(Area.RIDLEY, 17, 29, shaft=False)
        memory[GEAR] = 0xFF
        game.same_random_numbers()
        memory[SAMUS_X] = 56
        for frame in range(900):
            game.stay_healthy()
            memory[MISSILES] = memory[MAX_MISSILES] = 200
            memory[MISSILES_SELECTED] = 1
            game.hold_height(90)
            if frame > 200:
                memory[ENEMY_HITS_LEFT] = min(memory[ENEMY_HITS_LEFT], 1)
            game.run(1, *([Button.B] if frame % 8 < 4 else []), *([Button.RIGHT] if frame < 3 else []))
            self._record()
            if memory[RIDLEY_STATUE] or memory[KRAID_STATUE]:
                break
        game.run(300)
        return memory[RIDLEY_STATUE] != 0

    def _kill_mother_brain(self):
        game, memory = self.game, self.memory
        game.warp(Area.TOURIAN, 3, 11, shaft=False)
        game.same_random_numbers()
        memory[SAMUS_X] = 150
        for frame in range(1500):
            game.stay_healthy()
            memory[MISSILES], memory[MISSILES_SELECTED] = 200, 1
            if memory[MOTHER_BRAIN_STATUS] == 1 and memory[MAP_X] == 2:
                memory[MOTHER_BRAIN_HITS] = max(memory[MOTHER_BRAIN_HITS], 31)
            game.run(1, *attack_mother_brain(game, frame, height=104 if frame % 60 < 30 else 120))
            self._record()
            if memory[ESCAPE_TIMER_HIGH] != _NO_TIMER:
                return True
        return False

    def _run_to_the_shaft(self):
        for _ in self.game.walk(Button.LEFT, 700, y=112):
            self._record()
            if self.memory[MAP_X] == 1 and self.memory[SCROLL_X] == 0:
                return True
        return False

    def _climb_the_shaft(self):
        self.memory[SCROLL_DIRECTION], self.memory[MIRRORING] = UP, 0x2F
        self.memory[SAMUS_X] = 128
        for _ in self.game.fly(-4, 900, Button.A):
            self._record()
            if (self.memory[MAP_Y], self.memory[SCROLL_Y]) == _TOP_OF_SHAFT:
                return True
        return False

    def _ride_up_and_watch_the_ending(self):
        game, memory = self.game, self.memory
        game.set_flight(0, 0)
        memory[SAMUS_ACTION] = STANDING
        memory[SAMUS_X], memory[SAMUS_Y] = 128, memory[LIFT_Y] - 20
        memory[SAMUS_NAMETABLE] = memory[LIFT_NAMETABLE]
        game.through_walls(False)
        for frame in range(9000):
            in_game = memory[GAME_MODE] == 0
            if in_game:
                game.stay_healthy()
            game.run(1, *([Button.UP] if in_game and frame > 20 else []))
            self._record()
        return memory[GAME_MODE] != 0


def _play(rom):
    finale = Finale(rom)
    return finale.play(), finale


def _different_pixels(a, b):
    if a == b:
        return 0
    a, b = (np.frombuffer(zlib.decompress(packed), np.uint8) for packed in (a, b))
    return int((a != b).sum())


def check():
    (original_done, original), (vertical_done, vertical) = play_both(_play)
    difference = first_difference(original.states, vertical.states)
    # A picture or two at the switch from play to ending exist in one version only.
    steps = original.ending_pictures.keys() & vertical.ending_pictures.keys()
    different, visible = judge_differences(
        [_different_pixels(original.ending_pictures[step], vertical.ending_pictures[step]) for step in sorted(steps)])
    checker = vertical.checker
    return Result(
        original_done and vertical_done and not difference and not visible and not checker.wrong and len(steps) > 5000,
        f'{len(vertical.states)} frames, game state {"DIFFERS" if difference else "identical"}, '
        f'{len(steps)} ending pictures, {different} with a stray dot, {"VISIBLE" if visible else "none visible"}, '
        f'{checker.checked} pictures in play, {checker.wrong} wrong',
        tuple(filter(None, [difference, *checker.details])))
