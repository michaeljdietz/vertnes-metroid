"""Fly through every corridor and every shaft, there and back, and compare each picture with the map."""
from harness.emulator import Button
from harness.game import Game
from harness.result import Result
from harness.screen import PictureChecker
from harness.world import SCREENS, runs


def _follow(game, checker, run, movement, seen):
    for _ in movement:
        if not game.tall_on:
            continue
        camera = game.camera()
        if camera.screen not in run.screens:
            break
        checker.check(camera)
        seen.add(camera.screen)


def check(*areas):
    game = Game(through_walls=True)
    checker = PictureChecker(game, 'flight', live_rooms=False)
    start = game.snapshot()
    missed = []
    for area in areas:
        seen = set()
        for run in runs(area):
            game.warp_from(start, area, run.x, run.y, run.shaft)
            game.run(3)
            if run.shaft:
                frames = 75 * run.length + 40
                _follow(game, checker, run, game.fly(4, frames), seen)
                _follow(game, checker, run, game.fly(-4, frames, Button.A), seen)
            else:
                frames = 185 * run.length + 20
                _follow(game, checker, run, game.walk(Button.RIGHT, frames), seen)
                _follow(game, checker, run, game.walk(Button.LEFT, frames), seen)
        missed += [f'{area.name} {x},{y} never seen' for x, y in sorted(SCREENS[area] - seen)]
    passed = checker.wrong == 0 and checker.checked > 20_000
    return Result(passed, f'{checker.checked} pictures, {checker.wrong} wrong, {len(missed)} screens never seen',
                  tuple(checker.details + missed))
