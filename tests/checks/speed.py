"""Does the game run as fast as the original? Counts its steps while flying down the long shafts."""
from harness.config import ORIGINAL_ROM, VERTICAL_ROM
from harness.emulator import Button
from harness.game import Game
from harness.ram import FRAME_COUNT
from harness.result import Result
from harness.rooms import Area
from harness.world import runs


def _steps(rom):
    game = Game(rom, through_walls=True)
    start = game.snapshot()
    total = 0
    for area in Area:
        for run in runs(area):
            if not run.shaft or run.length < 3:
                continue
            game.warp_from(start, area, run.x, run.y, shaft=True)
            game.run(3)
            before = game.memory[FRAME_COUNT]
            for _ in game.fly(3, 240, Button.A):
                now = game.memory[FRAME_COUNT]
                total += now - before & 0xFF
                before = now
    return total


def check():
    original, vertical = _steps(ORIGINAL_ROM), _steps(VERTICAL_ROM)
    return Result(vertical >= .98 * original > 0, f'{vertical} game steps, original {original}')
