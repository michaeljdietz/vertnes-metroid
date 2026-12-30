#include "metroid.h"

#include <string.h>

#include "common.h"

enum { FIXED_BANK = 7, MAP_OFFSET = 0x253E };
enum { ROOM_POINTERS = 0x959A, STRUCTURE_POINTERS = 0x959C, BLOCK_TABLE = 0x959E };     /* in each area's bank */

unsigned char original[ORIGINAL_SIZE];

static const struct { const char *name; int bank; unsigned start_code; } areas[AREAS] = {
    [BRINSTAR] = { "Brinstar", 1, 0xC552 },
    [NORFAIR]  = { "Norfair",  2, 0xC583 },
    [KRAID]    = { "Kraid",    4, 0xC5B6 },
    [TOURIAN]  = { "Tourian",  3, 0xC590 },
    [RIDLEY]   = { "Ridley",   5, 0xC5C3 },
};

const char *area_name(Area area) { return areas[area].name; }
int area_bank(Area area) { return areas[area].bank; }

static unsigned read_byte(int bank, unsigned address)
{
    unsigned mapped = address < 0xC000u ? (unsigned)bank : (unsigned)FIXED_BANK;
    return original[mapped * BANK_SIZE + (address & 0x3FFFu)];
}
static unsigned read_word(int bank, unsigned address)
{
    return read_byte(bank, address) | read_byte(bank, address + 1) << 8;
}

/* ---- rooms ---- */
int room_count(Area area)
{
    int bank = area_bank(area);
    return (int)(read_word(bank, STRUCTURE_POINTERS) - read_word(bank, ROOM_POINTERS)) / 2;
}

/* A structure is a list of rows: one byte with indent and length, then the block numbers. $FF ends it. */
static void place_structure(int bank, unsigned structure, unsigned position, int palette, Room *room)
{
    unsigned block_table = read_word(bank, BLOCK_TABLE);
    int top = (int)(position >> 4), left = (int)(position & 15u);

    for (; read_byte(bank, structure) != 0xFF; top++) {
        unsigned header = read_byte(bank, structure), length = header & 15u ? header & 15u : 16u;
        int y = top, x = left + (int)(header >> 4);
        if (x >= COLUMNS) { x -= COLUMNS; y++; }                            /* the game runs on into the next row */

        for (unsigned i = 0; i < length && y < ROWS && x < COLUMNS; i++, x++) {
            unsigned number = read_byte(bank, structure + 1 + i) * 4u;
            Block *block = &room->block[y][x];
            for (unsigned k = 0; k < 4; k++)
                block->tile[k] = (unsigned char)read_byte(bank, block_table + ((number + k) & 0xFFu));
            if (palette >= 0) block->palette = (unsigned char)palette;
        }
        structure += 1 + length;
    }
}

static void read_doors(int bank, unsigned address, Room *room)
{
    enum { ENEMY = 1, DOOR = 2, LIFT = 4, STATUES = 6, SPAWNING_ENEMY = 7 };

    while (read_byte(bank, address) != 0xFF) {
        switch (read_byte(bank, address) & 15u) {
        case DOOR:
            if (read_byte(bank, address + 1) >> 4 == 0xA) room->door_right = true;
            if (read_byte(bank, address + 1) >> 4 == 0xB) room->door_left = true;
            address += 2;
            break;
        case LIFT: address += 2; break;
        case STATUES: address += 1; break;
        case ENEMY: case SPAWNING_ENEMY: address += 3; break;
        default: return;
        }
    }
}

void read_room(Area area, int number, Room *room)
{
    int bank = area_bank(area);
    unsigned address = read_word(bank, read_word(bank, ROOM_POINTERS) + 2u * (unsigned)number);
    unsigned room_palette = read_byte(bank, address++), position;

    memset(room, 0, sizeof *room);
    for (int y = 0; y < ROWS; y++)
        for (int x = 0; x < COLUMNS; x++) {
            memset(room->block[y][x].tile, EMPTY_TILE, sizeof room->block[y][x].tile);
            room->block[y][x].palette = room_palette & 3u;
        }

    /* Objects: position, structure number, palette. $FE is filler, $FD ends the list, $FF the room. */
    while ((position = read_byte(bank, address)) != 0xFD) {
        if (position == 0xFF) return;
        if (position == 0xFE) { address++; continue; }
        unsigned structure = read_word(bank, read_word(bank, STRUCTURE_POINTERS) + 2u * read_byte(bank, address + 1));
        unsigned palette = read_byte(bank, address + 2);
        place_structure(bank, structure, position, palette == room_palette ? -1 : (int)(palette & 3u), room);
        address += 3;
    }
    read_doors(bank, address + 1, room);
}

/* ---- graphics ---- */
enum { JSR = 0x20, JMP = 0x4C, LDY = 0xA0 };

/* An area's start code calls a run of  LDY #n / JSR LoadGraphics  that ends in a JMP. */
static unsigned find_graphics_loader(Area area)
{
    for (unsigned address = areas[area].start_code; address < areas[area].start_code + 0x30u; address++) {
        unsigned call = read_byte(FIXED_BANK, address), target = read_word(FIXED_BANK, address + 1);
        if ((call == JSR || call == JMP) && target >= 0xC604 && target < 0xC6D6
            && read_byte(FIXED_BANK, target) == LDY && read_byte(FIXED_BANK, target + 2) == JSR)
            return target;
    }
    die("graphics loader of %s not found", area_name(area));
}

void read_graphics(Area area, Graphics graphics)
{
    enum { PART_TABLE = 0xC6E0, PART_SIZE = 7, BACKGROUND = 0x1000 };       /* bank, source, target, size */

    memset(graphics, 0, sizeof(Graphics));
    for (unsigned address = find_graphics_loader(area);; address += 5) {
        unsigned part = PART_TABLE + PART_SIZE * read_byte(FIXED_BANK, address + 1);
        int bank = (int)read_byte(FIXED_BANK, part);
        unsigned source = read_word(FIXED_BANK, part + 1), target = read_word(FIXED_BANK, part + 3);
        unsigned size = read_word(FIXED_BANK, part + 5);
        for (unsigned i = 0; i < size; i++)
            if (target + i >= BACKGROUND && target + i < BACKGROUND + sizeof(Graphics))
                graphics[target + i - BACKGROUND] = (unsigned char)read_byte(bank, source + i);
        if (read_byte(FIXED_BANK, address + 2) == JMP) return;
    }
}

/* ---- world map ---- */
int room_on_map(int x, int y)
{
    if (x < 0 || x >= MAP_SIZE || y < 0 || y >= MAP_SIZE) return NO_ROOM;
    unsigned char room = original[MAP_OFFSET + y * MAP_SIZE + x];
    return room == 0xFF ? NO_ROOM : room;
}

/* The ROM has no table of which screen belongs to which area. This one is read off the map. */
static Area area_at(int x, int y)
{
    if (y <= 2) return BRINSTAR;
    if ((x == 1 && y <= 11) || (x == 3 && y >= 4 && y <= 7) || (x >= 4 && x <= 10 && y == 7)
        || (x == 10 && y >= 8 && y <= 11) || (x >= 2 && x <= 9 && y == 11)) return TOURIAN;
    if (y <= 8) return BRINSTAR;
    if (x <= 12) return y <= 15 || (x == 6 && y <= 19) || (x == 7 && y == 18) ? BRINSTAR : KRAID;
    if ((x == 13 && y <= 12) || (x >= 18 && x <= 22 && (y == 9 || y == 10)) || (x >= 14 && x <= 22 && y == 11))
        return BRINSTAR;
    return y <= 22 || (y == 23 && (x == 17 || x == 24 || x == 30)) ? NORFAIR : RIDLEY;
}

bool is_in_area(Area area, int x, int y)
{
    static const struct { int x, y; Area upper, lower; } shared_lift[] = {
        { 3, 3, BRINSTAR, TOURIAN }, { 22, 12, BRINSTAR, NORFAIR }, { 7, 19, BRINSTAR, KRAID }, { 25, 23, NORFAIR, RIDLEY },
    };
    if (room_on_map(x, y) == NO_ROOM) return false;
    for (size_t i = 0; i < sizeof shared_lift / sizeof shared_lift[0]; i++)
        if (x == shared_lift[i].x && y == shared_lift[i].y)
            return area == shared_lift[i].upper || area == shared_lift[i].lower;
    return area_at(x, y) == area;
}
