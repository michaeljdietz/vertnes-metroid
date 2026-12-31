# vertnes-metroid

**Metroid for upright screens.** This little program turns your own copy of Metroid (NES) into a tall version that fills a vertical screen, such as an arcade cabinet or a monitor turned on its side.

![A shaft in Brinstar: the original with black bars on the left, the vertical version on the right, with more platforms and enemies above and below](docs/screenshots/brinstar-shaft.png)

*The same spot on an upright screen: the original on the left, this version on the right.*

## What you get

- **A full upright screen.** No black bars. You see 43% more of the world at once.
- **See what's above and below you.** In the tall shafts the rooms next to yours are really there, so you can plan a jump, or look before you drop.
- **See enemies before you reach them.** In the shafts, those in the next room up or down are already in view. They wait until you arrive.
- **Enemies still behave.** They come in with their room, as before, and nothing pops up out of nowhere in the added part of the screen. Creatures that live in pipes still rise from their pipes in plain sight; that's Metroid.
- **Your shots fly farther.** They go on into the added part of the screen instead of vanishing at the old edge.
- **Corridors that look finished.** Ceilings and floors continue in the style of each area, with its own rock. Lava pits go deeper and open space stays open.
- **Energy and missiles at the top of the tall screen**, out of the way.
- **A tall title, ending and credits.** The planet's ground and the stars fill the screen, and the credits scroll over its full height.
- **The whole game, from the first room to the credits:** Brinstar, Norfair, both hideouts, Tourian and the escape.
- **It still plays like the original.** Same map, items, secrets, bosses, controls, speed and music. Passwords work as before.

What it is not: no new levels, no easier version, no extra saves. Menus and the password page are on black, as always.

The game is not included. You need your own Metroid file, the US version (`.nes`).

![Norfair: the lava is a thin strip in the original and deep in the vertical version](docs/screenshots/norfair-lava.png)

![A shaft in Kraid's hideout](docs/screenshots/kraid-shaft.png)

![The title screen: ground and stars fill the screen](docs/screenshots/title.png)

![A corridor in Ridley's hideout: ceiling and floor go on](docs/screenshots/ridley-corridor.png)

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
- A few enemies and shots appear or vanish inside the original part of the screen, for example Ridley's fireballs.
- At power-on the middle of the screen is gray for about a quarter second.

---

## For developers

    make                 # the program
    make rom             # metroid.nes -> build/metroidv.nes, program CRC 0DD42AB6
    make test            # full test, about 20 minutes on two processors
    make quicktest       # without the doors and the playthrough
    make screenshots     # the pictures in this readme
    make release         # all files in downloads/ (needs: pip install ziglang)

Building the program needs only a C compiler. The tests also need the core's source next to this repo (`../vertnes-libretro`, or `make test CORE=/path`), Python 3.11, `numpy` and `pillow`. Your original game goes here as `metroid.nes` (program CRC 70080810), or use `ROM=/path/to/file.nes`.

| Folder | Contents |
|---|---|
| `downloads/` | The ready-made programs, version 1.1.0 |
| `transformer/` | The program: `metroid.c` reads the original's rooms and map, `rock.c` works out what goes above and below, `convert.c` builds the new game, `main.c` and `find_game.c` deal with files. `runtime.s` is the 6502 code that goes into the game; after changing it, `make runtime` (needs cc65) |
| `tests/` | `playtest.py` runs everything. `checks/` has one file per check, `harness/` what they share, `core/` the test build of the core |
| `docs/design.md` | How it works, memory use, core registers |

### What the test covers

- **Rock and rooms:** every strip above and below a screen is worked out a second time by separate code and has to match block for block.
- **Pictures:** in flights through all corridors and shafts, at doors, in lifts, in boss fights and in a playthrough, the added lines of every picture have to be the ones worked out from the map.
- **The game itself:** boss fights, escape and ending are played in the original and the vertical game with the same buttons, and the game's state has to stay the same. The original part of title, story, menus and credits has to match as well, except for single star dots in the one picture where a page switches. The speed has to match, too.
- **Title, ending and credits:** ground and sky have to go on above and below, and the added credit lines have to be the credits.
- **The playthrough** goes from the title to the credits. Health and missiles are topped up, and Samus is steered and can pass through walls. 9 of the 251 doors are not opened by the door check.

The tests were tested as well: eight faults planted on purpose, such as one wrong tile, a wrong palette, enemies loaded too late or leftovers under the credits, were all caught.

Last full run, core 3.0.5:

    PASS rock fill by the rules           1030 strips, 0 problems
    PASS flights: Brinstar, Tourian       24208 pictures, 0 wrong, 17 screens never seen
    PASS flights: Norfair, Kraid, Ridley  38253 pictures, 0 wrong, 45 screens never seen
    PASS text screens                     11060 pictures of title, story, menu and password, 10 with a stray dot, none visible
    PASS title, ending, credits           4550 pictures of title and menus, 1792 of the ending, 6927 of the credits, 0 wrong
    PASS lifts                            8 of 8 rides right, 7156 pictures
    PASS enemies popping in               6867 pictures, 0 enemies popped in, 0 out
    PASS speed                            4532 game steps, original 4524
    PASS boss: Kraid                      2600 frames, game state identical, 0 wrong pictures
    PASS boss: Ridley                     2600 frames, game state identical, 0 wrong pictures
    PASS boss: Mother Brain               4200 frames, game state identical, 0 wrong pictures
    PASS escape and ending                10969 frames, game state identical, 8732 ending pictures, 395 with a stray dot, none visible, 2237 pictures in play, 0 wrong
    PASS doors: Brinstar, Norfair         131 of 132 doors walked through, 37459 pictures, 0 wrong
    PASS doors: Tourian, Kraid, Ridley    111 of 119 doors walked through, 38400 pictures, 0 wrong
    PASS playthrough                      title to credits: 161593 pictures, 0 wrong, 37 items, 3 bosses, 189 doors; 61 enemies popped in, 11 out (not a failure)
    ALL PASS in 1037 s

## Legal

This is an unofficial fan project. It is not made, approved or supported by Nintendo. Metroid is a trademark of Nintendo. The game is not included here, only a few screenshots of it; the program changes a copy you already have.
