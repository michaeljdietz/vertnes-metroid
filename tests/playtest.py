"""Plays through the whole game and checks every picture:  python3 tests/playtest.py [quick]

Usually started by `make test`; harness/config.py says which files it uses. `quick` leaves out the doors
and the playthrough. Exit code 0 only if every line says PASS.
"""
import multiprocessing
import os
import sys
import time
import traceback
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor
from typing import NamedTuple

from checks import bosses, doors, ending, flights, lifts, playthrough, pop_in, rock_fill, scenes, speed, text_screens
from harness.result import Result
from harness.rooms import Area


class Check(NamedTuple):
    name: str
    run: Callable[..., Result]
    arguments: tuple = ()
    slow: bool = False


CHECKS = (
    Check('rock fill by the rules', rock_fill.check),
    Check('flights: Brinstar, Tourian', flights.check, (Area.BRINSTAR, Area.TOURIAN)),
    Check('flights: Norfair, Kraid, Ridley', flights.check, (Area.NORFAIR, Area.KRAID, Area.RIDLEY)),
    Check('text screens', text_screens.check),
    Check('title, ending, credits', scenes.check),
    Check('lifts', lifts.check),
    Check('enemies popping in', pop_in.check, (Area.BRINSTAR, Area.NORFAIR, Area.KRAID)),
    Check('speed', speed.check),
    *(Check(f'boss: {name}', bosses.check, (name,)) for name in bosses.FIGHTS),
    Check('escape and ending', ending.check),
    Check('doors: Brinstar, Norfair', doors.check, (Area.BRINSTAR, Area.NORFAIR), slow=True),
    Check('doors: Tourian, Kraid, Ridley', doors.check, (Area.TOURIAN, Area.KRAID, Area.RIDLEY), slow=True),
    Check('playthrough', playthrough.check, slow=True),
)


def _run(check):
    try:
        return check.run(*check.arguments)
    except Exception as error:                                      # a crash is a failure, not the end of the test
        return Result(False, f'{type(error).__name__}: {error}', tuple(traceback.format_exc().splitlines()))


def main(arguments):
    checks = [check for check in CHECKS if not (check.slow and 'quick' in arguments)]
    started, all_passed = time.time(), True
    fresh_processes = multiprocessing.get_context('spawn')
    with ProcessPoolExecutor(os.cpu_count(), mp_context=fresh_processes, max_tasks_per_child=1) as pool:
        for check, result in zip(checks, pool.map(_run, checks), strict=True):
            all_passed &= result.passed
            print('PASS' if result.passed else 'FAIL', f'{check.name:<32}', result.summary, flush=True)
            if not result.passed:
                print(*(f'       {line}' for line in result.details[:20]), sep='\n', flush=True)
    print('ALL PASS' if all_passed else 'FAILED', f'in {time.time() - started:.0f} s')
    return 0 if all_passed else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
