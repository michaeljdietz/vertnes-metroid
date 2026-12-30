"""Fly the shafts slowly and watch every enemy: none may appear or vanish in plain view."""
from collections import Counter

from harness.emulator import Button
from harness.enemies import EnemyWatcher
from harness.game import Game
from harness.result import Result
from harness.world import runs


def check(*areas):
    game = Game(through_walls=True)
    start = game.snapshot()
    pictures, sightings = 0, []
    for area in areas:
        for run in runs(area):
            if not run.shaft:
                continue
            game.warp_from(start, area, run.x, run.y, shaft=True)
            game.run(3)
            for speed in (3, -3):
                watcher = EnemyWatcher(game)
                for _ in game.fly(speed, 95 * run.length + 40, Button.A):
                    camera = game.camera()
                    if camera.screen not in run.screens:
                        break
                    sightings += watcher.look(camera)
                    pictures += 1
    count = Counter(sighting.what for sighting in sightings)
    return Result(
        not sightings and pictures > 5000,
        f'{pictures} pictures, {count["appeared"] + count["faded in"]} enemies popped in, {count["vanished"]} out',
        tuple(map(str, sightings)))
