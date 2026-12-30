from typing import NamedTuple


class Result(NamedTuple):
    passed: bool
    summary: str
    details: tuple = ()         # printed when the check fails
