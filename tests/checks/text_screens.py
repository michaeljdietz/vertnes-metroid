"""Title, story, menu and password: every picture must be the original's, dot for dot."""
import hashlib
import random

from harness.config import ORIGINAL_ROM, VERTICAL_ROM
from harness.emulator import Button, Emulator
from harness.result import Result
from harness.screen import BAND


def _pictures(rom):
    """fingerprints of the original 240 lines while going through all text screens"""
    emulator = Emulator(rom)
    fingerprints = []

    def press(frames, *buttons):
        for _ in range(frames):
            emulator.run(1, *buttons)
            fingerprints.append(hashlib.md5(emulator.picture()[BAND:-BAND].tobytes()).digest())

    press(9000)                                                     # title, story and the title again
    for button in (Button.START, Button.DOWN, Button.SELECT, Button.START):
        press(4, button)
        press(20)
    press(160)                                                      # CONTINUE leads to the password page
    dice = random.Random(3)
    for _ in range(60):
        press(4, dice.choice((Button.LEFT, Button.RIGHT, Button.UP, Button.DOWN)))
        press(6)
        press(4, dice.choice((Button.A, Button.A, Button.B)))
        press(6)
    press(4, Button.START)                                          # a wrong password, and its message
    press(600)
    return fingerprints


def check():
    original, vertical = _pictures(ORIGINAL_ROM), _pictures(VERTICAL_ROM)
    different = sum(a != b for a, b in zip(original, vertical, strict=True))
    return Result(different == 0 and len(set(original)) > 100,
                  f'{len(original)} pictures of title, story, menu and password, {different} different from the original')
