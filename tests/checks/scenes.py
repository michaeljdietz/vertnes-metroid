"""Title, menus, ending and credits: what the added lines above and below them show."""
from typing import NamedTuple

import numpy as np
from harness.config import VERTICAL_ROM
from harness.emulator import Button, Emulator
from harness.ram import GAME_MODE, PPU_CONTROL, SCROLL_Y
from harness.result import Result
from harness.screen import BAND

from checks.ending import Finale

_GROUND_LINES = 16                                                  # the last two tile rows of the original picture


class _Verdict(NamedTuple):
    pictures: int
    problems: tuple


def _still_scene_problem(emulator):
    """ground, or black, has to go on below; above there may only be stars"""
    background = emulator.background()
    ground = background[-BAND - _GROUND_LINES:-BAND]
    expected = np.vstack([ground] * 4)[:BAND]
    if (background[-BAND:] != expected).any():
        return 'the ground does not go on below'
    if (background[:BAND] != background[0, 0]).any():
        return 'not only sky above'
    return ''


def _check_title_and_menus():
    emulator = Emulator(VERTICAL_ROM)
    problems, pictures = [], 0

    def watch(frames, *buttons):
        nonlocal pictures
        for _ in range(frames):
            emulator.run(1, *buttons)
            if emulator.tall_on:
                pictures += 1
                if problem := _still_scene_problem(emulator):
                    problems.append(f'title or menu, picture {pictures}: {problem}')

    watch(4200)                                                     # title and story, twice
    stars = sum(y < BAND for _, y, _ in emulator.sprites())
    if stars < 8:
        problems.append(f'only {stars} stars above the title')
    for button in (Button.START, Button.SELECT, Button.START):      # to the password page
        watch(4, button)
        watch(120)
    if any(y < BAND for _, y, _ in emulator.sprites()):
        problems.append('stars above the password page')
    return _Verdict(pictures, tuple(problems))


class _Credits:
    """Puts together one long strip from the original part of the pictures and compares the added lines with it."""

    def __init__(self):
        self._pictures = []                                         # (lines scrolled since the start, picture)
        self._page, self._last_page_bit = 0, 0

    def add(self, emulator):
        page_bit = int(emulator.zero_page[PPU_CONTROL]) & 2
        self._page += page_bit != self._last_page_bit
        self._last_page_bit = page_bit
        scrolled = self._page * 240 + int(emulator.zero_page[SCROLL_Y])
        self._pictures.append((scrolled, emulator.background().copy()))

    def verdict(self):
        last = self._pictures[-1][0]
        strip = np.full((BAND + last + 240 + BAND, 256), self._pictures[0][1][BAND, 0], np.uint8)
        for scrolled, picture in self._pictures:
            strip[BAND + scrolled:BAND + scrolled + 240] = picture[BAND:-BAND]
        problems = []
        for scrolled, picture in self._pictures:
            expected = strip[scrolled:scrolled + len(picture)]
            if scrolled == 0:                                       # nothing shows before the credits move
                expected = np.full_like(picture, picture[0, 0])
            if (picture != expected).any():
                problems.append(f'credits, {scrolled} lines scrolled: added lines are not the credits')
        return _Verdict(len(self._pictures), tuple(problems))


def _check_ending():
    finale = Finale(VERTICAL_ROM)
    game, problems, still = finale.game, [], 0
    credits_roll = _Credits()
    finished = False

    def look():
        nonlocal still, finished
        if not game.zero_page[GAME_MODE] or not game.tall_on:
            return
        shows_ground = (game.background()[-BAND - 1] != game.background()[0, 0]).any()
        finished |= not shows_ground and still > 100                # the ground is gone: credits from here on
        if finished:
            credits_roll.add(game)
            return
        still += 1
        if problem := _still_scene_problem(game):
            problems.append(f'ending, picture {still}: {problem}')

    finale.on_picture = look
    finale.play()
    verdict = credits_roll.verdict()
    return _Verdict(still, tuple(problems)), verdict


def check():
    title, (ending, credits_roll) = _check_title_and_menus(), _check_ending()
    problems = title.problems + ending.problems + credits_roll.problems
    enough = title.pictures > 4000 and ending.pictures > 1500 and credits_roll.pictures > 5000
    return Result(not problems and enough,
                  f'{title.pictures} pictures of title and menus, {ending.pictures} of the ending, '
                  f'{credits_roll.pictures} of the credits, {len(problems)} wrong', problems)
