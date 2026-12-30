# vertical-metroid

Turns Metroid (USA, NES) into a tall game: 256 x 344 instead of 256 x 240, for an upright arcade screen. 52 more lines above and 52 below the original picture, filled with the real rooms or matching rock, not black bars.

It runs only on the vertical NES core ([vertical-nes-libretro](https://github.com/michaeljdietz/vertical-nes-libretro)), version 3.0.4 or newer. The game file and the core are not in this repo.

## Use

Put your own `metroid.nes` here (program CRC 70080810, checked), then

    make rom          # writes build/metroidv.nes, program CRC D9339AD5
    make test         # full test, about 22 minutes
    make quicktest    # without the doors and the playthrough

`make rom` needs only a C compiler. The tests also need the core's source next to this repo (`../vertical-nes-libretro`, or `make test CORE=/path`), Python 3, `numpy` and `pillow`. Another game file: `make rom ROM=/path/to/file.nes`.

## What is here

| Folder | Contents |
|---|---|
| `transformer/` | `metroid_transform.c`, the transformer. `runtime.s`, the 6502 code it puts into the game. After changing `runtime.s`: `make runtime` (needs cc65), which writes `runtime_bin.h` |
| `tests/` | `playtest.py`, the one command that runs everything, and its parts |
| `tests/core/` | `nvtest.c`: the unchanged core plus windows for the tests. `corehost.c`, `compare.sh`: run two builds of the core with the same buttons and compare picture and sound |
| `tests/dev/` | Scripts from the development (drawings, single checks). Not part of the test, not kept up |
| `tests/standin/` | The first test core, a patch for fceumm (GPL 2). Out of date, only for `verify.py`, `verify2.py` and `wt.py` in `dev` |
| `art/` | Logo, title and gameplay pictures for the menu |
| `docs/design.md` | How it works, memory use, core registers |

## Playing it

- B = shoot, A = jump, Start = start and pause, Select = beam / missiles.
- Turn the core option `nesvert_view_flip` off for this game. Otherwise Select + Up (shooting missiles upward) flips the tall view.
- Passwords work as in the original. The core has no save states.

## What the test covers

Every picture is compared with the picture worked out from the game's map: seams, black areas, bad repeats, pop-in, text, lifts, doors, bosses, escape and ending, and a guided run from the title to the credits.

The guided run has help: health and missiles are topped up, Samus is steered and can pass through walls.

## Known

- 9 of the 251 doors are not reached by the test.
- In the playthrough, Ridley's fireballs, pipe enemies and a few other types appear or vanish mid-screen. The few others were not looked into.
- For about a quarter second at power-on the original 240 lines are gray, before the game sets its colors.
- Not tested: a real Raspberry Pi, a CRT, sound by ear, a playthrough by hand.
