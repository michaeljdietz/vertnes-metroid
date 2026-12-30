"""Metroid, with a hand on the controls and one in its memory."""
from .config import VERTICAL_ROM
from .emulator import Button, Emulator
from .ram import (
    AREA_START_X,
    AREA_START_Y,
    CURRENT_BANK,
    DOOR_ON_NAMETABLE_0,
    DOOR_ON_NAMETABLE_3,
    DOOR_STATUS,
    FRAME_COUNT,
    GAME_MODE,
    HEALTH_CHANGE_HIGH,
    HEALTH_CHANGE_LOW,
    HEALTH_HIGH,
    HEALTH_LOW,
    IN_AREA,
    MAIN_ROUTINE,
    MIRRORING,
    RANDOM_1,
    RANDOM_2,
    SAMUS_ACCELERATION_X,
    SAMUS_ACCELERATION_Y,
    SAMUS_ACTION,
    SAMUS_BLINK,
    SAMUS_FRACTION_X,
    SAMUS_FRACTION_Y,
    SAMUS_HIT,
    SAMUS_SPEED_X,
    SAMUS_SPEED_Y,
    SAMUS_X,
    SAMUS_Y,
    SCROLL_DIRECTION,
    SPARE_ROUTINE,
    SWITCH_PENDING,
    TALL_ON,
    WALL_TESTS,
)
from .rooms import GAME_AREA_NUMBER
from .screen import Camera

PLAYING, NORMAL_PLAY = 0, 3
STANDING, RUNNING, JUMPING, MORPH_BALL, POINTING_UP, ON_LIFT = 0, 1, 2, 3, 5, 9
UP, DOWN = 0, 1                 # scroll directions
_NO_WALL = (0x38, 0x60)         # SEC, RTS


class Game(Emulator):
    def __init__(self, rom_path=VERTICAL_ROM, through_walls=False):
        super().__init__(rom_path)
        self.is_vertical = rom_path == VERTICAL_ROM
        self._wall_code = {address + i: self.memory[address + i] for address in WALL_TESTS for i in (0, 1)}
        self._start_new_game()
        self.through_walls(through_walls)

    def _start_new_game(self):
        self.run(120)
        while not self.playing:
            self.run(4, Button.START)
            self.run(30)
        self.run(200)

    @property
    def playing(self):
        return self.memory[GAME_MODE] == PLAYING and self.memory[MAIN_ROUTINE] == NORMAL_PLAY

    def camera(self):
        return Camera.of_picture(self.zero_page)

    def through_walls(self, on):
        for address in WALL_TESTS:
            for i in (0, 1):
                self.memory[address + i] = _NO_WALL[i] if on else self._wall_code[address + i]

    def same_random_numbers(self):
        """Start the game's random numbers and frame counter from fixed values, to compare two runs."""
        self.memory[RANDOM_1], self.memory[RANDOM_2], self.memory[FRAME_COUNT] = 17, 99, 0

    def warp(self, area, x, y, shaft, direction=DOWN):
        """Start over in this area at map screen x, y, using the game's own start routine."""
        memory = self.memory
        memory[IN_AREA] = 0x10 | GAME_AREA_NUMBER[area]
        memory[SWITCH_PENDING] = area + 1
        for _ in range(60):
            self.run()
            if memory[SWITCH_PENDING] == 0 and memory[CURRENT_BANK] == area:
                break
        else:
            raise RuntimeError(f'no switch to {area.name}')
        self.run(12)

        real_start = memory[AREA_START_X], memory[AREA_START_Y]
        memory[AREA_START_X], memory[AREA_START_Y] = x, y
        memory[GAME_MODE], memory[MAIN_ROUTINE] = PLAYING, 1        # 1 = set up the area
        self.run(12)
        memory[AREA_START_X], memory[AREA_START_Y] = real_start

        memory[MAIN_ROUTINE] = NORMAL_PLAY
        memory[SAMUS_ACTION] = STANDING
        memory[SPARE_ROUTINE] = 0
        memory[SCROLL_DIRECTION] = direction if shaft else 2
        memory[MIRRORING] = 0x2F if shaft else 0x27
        memory[SAMUS_Y], memory[SAMUS_X] = 120, 128
        self.stay_healthy()
        self.run(2)

    def warp_from(self, snapshot, area, x, y, shaft, direction=DOWN):
        """warp, but always from the same saved state, so that every test starts alike"""
        self.restore(snapshot)
        if self.is_vertical:
            self.memory[TALL_ON] = 0
        self.warp(area, x, y, shaft, direction)

    # --- help for Samus ---
    def stay_healthy(self):
        for address, value in ((HEALTH_HIGH, 0x09), (HEALTH_LOW, 0x90), (SAMUS_BLINK, 0), (SAMUS_HIT, 0),
                               (HEALTH_CHANGE_LOW, 0), (HEALTH_CHANGE_HIGH, 0)):
            self.memory[address] = value

    def hold_height(self, y=None):
        """no falling; optionally at a fixed height"""
        for address in (SAMUS_ACCELERATION_Y, SAMUS_SPEED_Y, SAMUS_FRACTION_Y):
            self.memory[address] = 0
        if y is not None:
            self.memory[SAMUS_Y] = y

    def set_flight(self, speed_x, speed_y):
        """steer Samus as if she were in the middle of a jump"""
        for address, value in (
                (SAMUS_ACCELERATION_Y, 0), (SAMUS_ACCELERATION_X, 0), (SAMUS_ACTION, JUMPING), (SAMUS_SPEED_Y, speed_y),
                (SAMUS_SPEED_X, speed_x), (SAMUS_FRACTION_Y, 0), (SAMUS_FRACTION_X, 0)):
            self.memory[address] = value

    # --- moving through the map, one picture at a time ---
    def fly(self, speed_y, frames, *buttons):
        for _ in range(frames):
            self.stay_healthy()
            self.set_flight(0, speed_y)
            self.run(1, *buttons)
            yield

    def walk(self, button, frames, y=120):
        """run sideways at a fixed height, past doors as well"""
        for _ in range(frames):
            self.stay_healthy()
            self.hold_height(y)
            for address in (DOOR_ON_NAMETABLE_3, DOOR_ON_NAMETABLE_0, DOOR_STATUS):
                self.memory[address] = 0
            self.keep_running()
            self.run(1, button)
            yield

    def keep_running(self):
        if self.memory[SAMUS_ACTION] not in (RUNNING, JUMPING, MORPH_BALL, POINTING_UP):
            self.memory[SAMUS_ACTION] = RUNNING
