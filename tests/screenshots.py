"""Takes the pictures for the readme:  make screenshots

Each shows the original and the vertical game at the same spot, on an upright screen.
"""
from typing import NamedTuple

import numpy as np
from harness.config import ORIGINAL_ROM, REPO, VERTICAL_ROM
from harness.emulator import Button, Emulator
from harness.game import Game
from harness.ram import SAMUS_X
from harness.rooms import Area
from PIL import Image

FOLDER = REPO / 'docs' / 'screenshots'
SCALE, GAP = 2, 16


class Scene(NamedTuple):
    name: str
    area: Area
    x: int
    y: int
    shaft: bool
    frames: int
    speed_y: int = 0            # for shafts: flying speed
    samus_x: int = 128


SCENES = (
    Scene('brinstar-shaft', Area.BRINSTAR, 11, 4, True, 60, 3),
    Scene('norfair-lava', Area.NORFAIR, 16, 14, False, 165),
    Scene('kraid-shaft', Area.KRAID, 7, 23, True, 60, 3, samus_x=100),
    Scene('ridley-corridor', Area.RIDLEY, 20, 25, False, 70),
)


def take_title(rom):
    emulator = Emulator(rom)
    emulator.run(500)
    return emulator.rgb[emulator.picture()]


def take(rom, scene):
    game = Game(rom, through_walls=True)
    game.never_slow_down()
    game.same_random_numbers()
    game.warp(scene.area, scene.x, scene.y, scene.shaft)
    game.memory[SAMUS_X] = scene.samus_x
    for _ in game.fly(scene.speed_y, scene.frames) if scene.shaft else game.walk(Button.RIGHT, scene.frames):
        pass
    return game.rgb[game.picture()]


def save_side_by_side(name, original, vertical):
    gap = np.full((original.shape[0], GAP, 3), 128, np.uint8)
    both = Image.fromarray(np.hstack([original, gap, vertical]))
    both.resize((both.width * SCALE, both.height * SCALE), Image.NEAREST).save(FOLDER / f'{name}.png', optimize=True)


def main():
    FOLDER.mkdir(parents=True, exist_ok=True)
    save_side_by_side('title', take_title(ORIGINAL_ROM), take_title(VERTICAL_ROM))
    for scene in SCENES:
        save_side_by_side(scene.name, take(ORIGINAL_ROM, scene), take(VERTICAL_ROM, scene))


if __name__ == '__main__':
    main()
