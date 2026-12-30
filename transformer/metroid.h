/* The original game: its rooms, graphics and world map. */
#ifndef METROID_H
#define METROID_H

#include <stdbool.h>

enum { ORIGINAL_SIZE = 0x20000, BANK_SIZE = 0x4000 };
enum { ROWS = 15, COLUMNS = 16 };                   /* of a room, in blocks */
enum { MAP_SIZE = 32, NO_ROOM = -1, LIFT_ROOM = 1 };
enum { EMPTY_TILE = 0xFF };

typedef enum { BRINSTAR, NORFAIR, KRAID, TOURIAN, RIDLEY, AREAS } Area;     /* the game's own numbers */
typedef enum { ABOVE, BELOW } Side;

typedef struct { unsigned char tile[4], palette; } Block;                   /* 2 x 2 tiles, row by row */
typedef struct { Block block[ROWS][COLUMNS]; bool door_left, door_right; } Room;
typedef unsigned char Graphics[4096];                                       /* 256 background tiles */

extern unsigned char original[ORIGINAL_SIZE];                               /* the ROM without its header */

const char *area_name(Area area);
int area_bank(Area area);
int room_count(Area area);
void read_room(Area area, int number, Room *room);
void read_graphics(Area area, Graphics graphics);

int room_on_map(int x, int y);                                              /* or NO_ROOM */
bool is_in_area(Area area, int x, int y);                                   /* can it be on view while the area is active? */

#endif
