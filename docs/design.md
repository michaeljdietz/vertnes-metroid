# How it works

## Picture
- 344 lines = 52 extra, 240 original, 52 extra. The energy display moves to the top.
- Shafts, lifts and hidden passages show the real rooms above and below, read from the world map.
- Corridors have nothing above or below in the game, so the rock goes on: the transformer learns which blocks follow each other in that area's real rooms and continues by those rules. Lava and openings go straight on.
- All of this is worked out by the transformer and stored as strips, 8 tile rows above and below each map screen.
- Enemies of the rooms just above and below are loaded early and stand still until their room is loaded.

## Title, menus, ending, credits
- Below the picture its last two tile rows go on, read from video memory for every picture: ground in the title and the ending, black in the menus.
- Above are ten more stars. They copy tile and palette of ten of the game's own stars, so they twinkle and fade with them.
- The credits scroll. The rows to come are in video memory in time. The rows that have left at the top get overwritten too early, so each is saved when it leaves.

## Game file: 256 KB, 16 banks, mapper 1 (MMC1)
| Bank | Contents |
|---|---|
| 0-6 | original |
| 7 | runtime and tables; $B800: title, ending and credits |
| 8-14 | strips |
| 15 | original fixed bank with hooks |

## Memory
The runtime lives in cartridge RAM, $7400-$77EF and $7800-$7FFF. **Never use $77F0-$77FD**: it belongs to the Metroids in Tourian. Overwriting it crashes the game. Checked by logging every read and write of the original game in all tests.

## Core registers used
| Register | Use |
|---|---|
| $4100 | control. $2F while the tall picture is on, 0 = normal 240-line view |
| $4107-$4109 | 0, no separate score area |
| $410E | 2 = added code takes no processor time, so the game keeps its speed |
| $4110-$4117 | tiles of the bands and the edge column. The palette is set for each tile |
| $4120-$4125 | extra sprites |

## Room buffers and engine
Rooms are 256 x 240. The game keeps two of them at $6000 and $6400. Shafts scroll up and down, corridors sideways.
