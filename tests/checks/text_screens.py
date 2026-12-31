"""Title, story, menu and password: the original 240 lines must be the original's."""
import random

from harness.compare import judge_differences
from harness.config import ORIGINAL_ROM, VERTICAL_ROM
from harness.emulator import Button, Emulator
from harness.result import Result
from harness.screen import BAND


def _button_presses():
    """(frames, buttons) through all text screens"""
    yield 9000, ()                                                  # title, story and the title again
    for button in (Button.START, Button.DOWN, Button.SELECT, Button.START):
        yield 4, (button,)
        yield 20, ()
    yield 160, ()                                                   # CONTINUE leads to the password page
    dice = random.Random(3)
    for _ in range(60):
        yield 4, (dice.choice((Button.LEFT, Button.RIGHT, Button.UP, Button.DOWN)),)
        yield 6, ()
        yield 4, (dice.choice((Button.A, Button.A, Button.B)),)
        yield 6, ()
    yield 4, (Button.START,)                                        # a wrong password, and its message
    yield 600, ()


def _pictures(rom):
    emulator = Emulator(rom)
    for frames, buttons in _button_presses():
        for _ in range(frames):
            emulator.run(1, *buttons)
            yield emulator.picture()[BAND:-BAND]


def check():
    dots, contents = [], set()
    for original, vertical in zip(_pictures(ORIGINAL_ROM), _pictures(VERTICAL_ROM), strict=True):
        dots.append(int((original != vertical).sum()))
        contents.add(hash(original.tobytes()))
    different, visible = judge_differences(dots)
    return Result(not visible and len(contents) > 100,
                  f'{len(dots)} pictures of title, story, menu and password, {different} with a stray dot, '
                  f'{"VISIBLE" if visible else "none visible"}')
