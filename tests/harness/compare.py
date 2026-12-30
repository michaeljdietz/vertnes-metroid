"""Plays the original and the vertical game with the same buttons and compares what happens in them."""
from .config import ORIGINAL_ROM, VERTICAL_ROM

_INVISIBLE_DOTS = 12


def first_difference(original, vertical):
    """'' when both lists of states are the same"""
    if len(original) != len(vertical):
        return f'{len(original)} steps in the original, {len(vertical)} in the vertical game'
    for step, (a, b) in enumerate(zip(original, vertical, strict=True)):
        if a != b:
            return f'step {step}: original {a}, vertical {b}'
    return ''


def play_both(play):
    """play(rom) -> anything, for the original and for the vertical game"""
    return play(ORIGINAL_ROM), play(VERTICAL_ROM)


def judge_differences(dots):
    """`dots`: how many pixels each picture differs in. Returns the number of pictures that differ at all, and
    whether a player could see it.

    When the game switches the page, a few stars that hide behind the background can be off for a single
    picture. That is allowed; anything bigger, or in two pictures in a row, is not.
    """
    in_a_row = any(a and b for a, b in zip(dots, dots[1:], strict=False))
    return sum(map(bool, dots)), in_a_row or max(dots, default=0) > _INVISIBLE_DOTS
