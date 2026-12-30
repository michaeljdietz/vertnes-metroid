"""Plays the original and the vertical game with the same buttons and compares what happens in them."""
from .config import ORIGINAL_ROM, VERTICAL_ROM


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
