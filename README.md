# vertnes-metroid

**Metroid for upright screens.** This little program turns your own copy of Metroid (NES) into a tall version that fills a vertical screen, such as an arcade cabinet or a monitor turned on its side.

![Drawing: on an upright screen the original has black bars above and below; the vertical version fills the whole screen](docs/before-after.svg)

*A drawing, not a picture of the game.*

## What you get

- **A full upright screen.** No black bars. You see 43% more of the world at once.
- **See what's above and below you.** In the tall shafts the rooms next to yours are really there, so you can plan a jump, or look before you drop.
- **See enemies before you reach them.** In the shafts, those in the next room up or down are already in view. They wait until you arrive.
- **Corridors that look finished.** Ceilings and floors continue in the style of each area, with its own rock. Lava pits go deeper and open space stays open.
- **Energy and missiles at the top of the tall screen**, out of the way.
- **The whole game, from the first room to the credits:** Brinstar, Norfair, both hideouts, Tourian and the escape.
- **It still plays like the original.** Same map, items, secrets, bosses, controls, speed and music. Passwords work as before.

What it is not: no new levels, no easier version, no extra saves. The title, the menus and the ending look as they always did, in the middle of the screen.

The game is not included. You need your own Metroid file, the US version (`.nes`).

## 1. Make the vertical game

Download the zip for your computer and unpack it. Nothing to install or build.

| Computer | Download |
|---|---|
| Windows (64-bit) | [vertnes-metroid-windows.zip](https://github.com/michaeljdietz/vertnes-metroid/raw/main/downloads/vertnes-metroid-windows.zip) |
| Mac (Apple silicon and Intel) | [vertnes-metroid-mac.zip](https://github.com/michaeljdietz/vertnes-metroid/raw/main/downloads/vertnes-metroid-mac.zip) |
| Linux PC (64-bit) | [vertnes-metroid-linux.zip](https://github.com/michaeljdietz/vertnes-metroid/raw/main/downloads/vertnes-metroid-linux.zip) |
| RetroPie (any Raspberry Pi) | [vertnes-metroid-retropie.zip](https://github.com/michaeljdietz/vertnes-metroid/raw/main/downloads/vertnes-metroid-retropie.zip) |

1. Copy your Metroid file into the unpacked folder, next to the program. Its name doesn't matter.
2. Start the program. **Windows, Mac:** double-click it. **Linux, RetroPie:** open a terminal in the folder and type `./vertnes-metroid`.
3. The new game appears in the same folder: `Metroid (Vertical).nes`. Your original stays as it is.

On Windows you can also drop the game file onto the program. For a RetroPie it is often easiest to do this on a Windows or Mac computer and copy only the new game over.

**First start:** the programs are not signed, so the computer may warn you.
- Windows, "Windows protected your PC": *More info*, then *Run anyway*.
- Mac: close the warning, open *System Settings > Privacy & Security*, scroll down and choose *Open Anyway*.

## 2. Play it

The tall version runs only on the vertical NES core for RetroArch and RetroPie, [vertnes-libretro](https://github.com/michaeljdietz/vertnes-libretro), version 3.0.4 or newer; take the newest, its sound is better. It comes ready-made too. Other NES emulators can't show the tall picture. Install the core as described there, then start `Metroid (Vertical).nes` with it.

- B = shoot, A = jump, Start = start and pause, Select = switch between beam and missiles.
- **Set the core option `nesvert_view_flip` to `disabled` for this game.** Otherwise shooting missiles upward (Select + Up) switches to the normal view.
- Use Metroid's own passwords to continue later. The core has no save states.

## If it doesn't work

| Message or problem | What to do |
|---|---|
| Metroid was not found | The `.nes` file must be in the same folder as the program |
| not the US version, or it was changed | You need an unmodified Metroid (USA). Hacks, translations and the European version don't work |
| this is a .zip file | Unpack it and use the `.nes` file inside |
| cannot write the new game file | Move the folder somewhere you may write, such as the desktop |
| Black screen, or the game doesn't start | The core is older than 3.0.4, or another NES emulator is being used |

## Known limits

- The game has been checked by an automatic playthrough, not yet by hand on a real cabinet.
- Some shots and a few enemies can appear or vanish in the middle of the screen, for example Ridley's fireballs.
- At power-on the middle of the screen is gray for about a quarter second.

---

## For developers

    make                 # the program
    make rom             # metroid.nes -> build/metroidv.nes, program CRC D9339AD5
    make test            # full test, 15 to 25 minutes
    make quicktest       # without the doors and the playthrough
    make release         # all files in downloads/ (needs: pip install ziglang)

Building the program needs only a C compiler. The tests also need the core's source next to this repo (`../vertnes-libretro`, or `make test CORE=/path`), Python 3, `numpy` and `pillow`. Your original game goes here as `metroid.nes` (program CRC 70080810), or use `ROM=/path/to/file.nes`.

| Folder | Contents |
|---|---|
| `downloads/` | The ready-made programs, version 1.0.0 |
| `transformer/` | `vertnes_metroid.c`, the program. `runtime.s`, the 6502 code it puts into the game. After changing `runtime.s`: `make runtime` (needs cc65), which writes `runtime_bin.h`. `release.py` makes the downloads |
| `tests/` | `playtest.py`, the one command that runs everything, and its parts |
| `tests/core/` | `nvtest.c`: the unchanged core plus windows for the tests. `corehost.c`, `compare.sh`: run two builds of the core with the same buttons and compare picture and sound |
| `tests/dev/` | Scripts from the development. Not part of the test, not kept up |
| `docs/design.md` | How it works, memory use, core registers |

### What the test covers

Every picture is compared with the one worked out from the game's map: seams, black areas, bad repeats, pop-in, text, lifts, doors, bosses, escape and ending, and a guided run from the title to the credits. In that run health and missiles are topped up, and Samus is steered and can pass through walls. 9 of the 251 doors are not reached.

Last full run, Dec 29, 2026, core 3.0.4:

    PASS rock fill by rule                strips checked 1030 problems {}
    PASS flights Brinstar, Tourian        24208 frames, 0 wrong pictures
    PASS flights Norfair, Kraid, Ridley   38253 frames, 0 wrong pictures
    PASS text screens                     11040 pictures of title, story, menu and password, 0 different from the original
    PASS lifts                            8 of 8 rides right
    PASS pop-in, shafts                   6867 frames, 0 in, 0 out
    PASS speed                            4532 game steps, original 4524
    PASS boss kraid                       2600 frames, game state identical
    PASS boss ridley                      2600 frames, game state identical
    PASS boss mb                          4200 frames, game state identical
    PASS escape and ending                escape and ending, 12257 frames, 8732 ending pictures, 0 different
    PASS doors 1-3                        136 of 137 doors walked through, 0 wrong pictures
    PASS doors 4-5                        106 of 114 doors walked through, 0 wrong pictures
    PASS guided playthrough               title to credits: 166626 frames, 37 items, 3 bosses, 189 doors, 0 wrong pictures
    ALL PASS in 911 s

## Legal

This is an unofficial fan project. It is not made, approved or supported by Nintendo. Metroid is a trademark of Nintendo. No game, game graphics or game music is included here; the program only changes a copy you already have.
