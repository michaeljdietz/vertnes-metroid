/* Corridors have nothing above or below them in the game. The rock there goes on by example: blocks are
 * numbered, and the area's real rooms show which numbers sit on top of and beside each other.
 */
#include "rock.h"

#include <string.h>

#include "common.h"

enum { MAX_BLOCKS = 256, MAX_ROOMS = 64 };
enum { MAX_WEIGHT = 12 };                                                   /* very common pairs don't always win */
enum { MIN_USES = 6 };                                                      /* rarer blocks are decoration */
enum { MIN_FLOOR = 5 };                                                     /* this many alike in the bottom row: maybe lava */

typedef struct {
    int block[ROWS][COLUMNS];                                               /* block numbers */
    bool on_map;
    bool open_top, open_bottom, open_left, open_right, door_left, door_right;
} RoomPlan;

static struct {
    Area area;
    int rooms;
    RoomPlan room[MAX_ROOMS];

    int blocks;
    Block block[MAX_BLOCKS];
    int uses[MAX_BLOCKS];
    int on_top_of[MAX_BLOCKS][MAX_BLOCKS];                                  /* [upper][lower] */
    int beside[MAX_BLOCKS][MAX_BLOCKS];                                     /* [left][right] */
    int floors[MAX_BLOCKS];                                                 /* rooms with this block along the bottom */
    bool at_door[MAX_BLOCKS];

    bool empty[MAX_BLOCKS], lava[MAX_BLOCKS], rock[MAX_BLOCKS];
    int rock_list[MAX_BLOCKS], rocks;
} known;

static int smaller(int a, int b) { return a < b ? a : b; }

/* ---- learning ---- */
static int number_of(const Block *block)
{
    for (int i = 0; i < known.blocks; i++)
        if (!memcmp(&known.block[i], block, sizeof *block)) return i;
    if (known.blocks == MAX_BLOCKS) die("too many different blocks");
    known.block[known.blocks] = *block;
    return known.blocks++;
}

static bool is_empty_block(const Block *block)
{
    for (int i = 0; i < 4; i++) if (block->tile[i] != EMPTY_TILE) return false;
    return true;
}
static bool has_empty_tile(const Block *block) { return memchr(block->tile, EMPTY_TILE, sizeof block->tile) != NULL; }

static void read_plan(int number)
{
    Room room;
    RoomPlan *plan = &known.room[number];

    read_room(known.area, number, &room);
    for (int y = 0; y < ROWS; y++)
        for (int x = 0; x < COLUMNS; x++) {
            int block = plan->block[y][x] = number_of(&room.block[y][x]);
            known.empty[block] = is_empty_block(&room.block[y][x]);
        }
    for (int x = 0; x < COLUMNS; x++) {
        plan->open_top |= known.empty[plan->block[0][x]];
        plan->open_bottom |= known.empty[plan->block[ROWS - 1][x]];
    }
    for (int y = 2; y < ROWS - 2; y++) {                                    /* a gap right at the top is no way out */
        plan->open_left |= known.empty[plan->block[y][0]];
        plan->open_right |= known.empty[plan->block[y][COLUMNS - 1]];
    }
    plan->door_left = room.door_left;
    plan->door_right = room.door_right;
}

static void count_neighbors(const RoomPlan *plan)
{
    for (int y = 0; y < ROWS; y++)
        for (int x = 0; x < COLUMNS; x++) {
            int here = plan->block[y][x];
            known.uses[here]++;
            if (y + 1 < ROWS) known.on_top_of[here][plan->block[y + 1][x]]++;
            if (x + 1 < COLUMNS) known.beside[here][plan->block[y][x + 1]]++;
        }
}

static void note_floor_and_doors(const RoomPlan *plan)
{
    const int *floor = plan->block[ROWS - 1];
    for (int x = 0; x < COLUMNS; x++) {
        int alike = 0;
        for (int i = 0; i < COLUMNS; i++) alike += floor[i] == floor[x];
        if (alike >= MIN_FLOOR) known.floors[floor[x]]++;
    }
    for (int y = 5; y < 8; y++) {
        if (plan->door_left) known.at_door[plan->block[y][0]] = true;
        if (plan->door_right) known.at_door[plan->block[y][COLUMNS - 1]] = true;
    }
}

/* lava = nearly one flat color, along the bottom of rooms, never stacked. Rock = common, solid, no door frame. */
static void classify(int number, const Graphics graphics)
{
    const Block *block = &known.block[number];
    int pixels[4] = { 0 }, brightest = 0;
    bool solid = true;

    for (int i = 0; i < 4; i++) {
        const unsigned char *tile = graphics + block->tile[i] * 16;
        int drawn = 0;
        for (int y = 0; y < 8; y++)
            for (int x = 0; x < 8; x++) {
                int color = (tile[y] >> x & 1) | (tile[y + 8] >> x & 1) << 1;
                pixels[color]++;
                drawn += color != 0;
            }
        if (drawn * 100 <= 12 * 64) solid = false;
    }
    for (int color = 1; color < 4; color++) if (pixels[color] > brightest) brightest = pixels[color];

    bool flat = brightest * 100 > 70 * 256 && pixels[0] * 100 < 12 * 256;
    known.lava[number] = flat && !has_empty_tile(block) && known.floors[number] && !known.on_top_of[number][number];
    known.rock[number] = solid && !has_empty_tile(block) && !known.lava[number] && !known.at_door[number]
                         && known.uses[number] >= MIN_USES;
    if (known.rock[number]) known.rock_list[known.rocks++] = number;
}

void learn_area(Area area)
{
    Graphics graphics;

    memset(&known, 0, sizeof known);
    known.area = area;
    known.rooms = room_count(area);
    if (known.rooms > MAX_ROOMS) die("too many rooms in %s", area_name(area));

    for (int y = 0; y < MAP_SIZE; y++)
        for (int x = 0; x < MAP_SIZE; x++) {
            if (!is_in_area(area, x, y)) continue;
            if (room_on_map(x, y) >= known.rooms) die("map screen %d,%d is not in %s", x, y, area_name(area));
            known.room[room_on_map(x, y)].on_map = true;
        }
    for (int number = 0; number < known.rooms; number++) {
        read_plan(number);
        if (!known.room[number].on_map) continue;
        count_neighbors(&known.room[number]);
        note_floor_and_doors(&known.room[number]);
    }
    read_graphics(area, graphics);
    for (int number = 0; number < known.blocks; number++) classify(number, graphics);
    if (!known.rocks) die("no rock in %s", area_name(area));
}

/* ---- rock ---- */
static int count_in_room(const RoomPlan *plan, int block)
{
    int count = 0;
    for (int y = 0; y < ROWS; y++) for (int x = 0; x < COLUMNS; x++) count += plan->block[y][x] == block;
    return count;
}

/* the stackable rock this room uses most */
static int plain_wall(const RoomPlan *plan)
{
    int wall = known.rock_list[0], best = 0;
    for (int i = 0; i < known.rocks; i++) {
        int block = known.rock_list[i], stacked = known.on_top_of[block][block];
        int score = stacked ? count_in_room(plan, block) * 1000 + stacked : 0;
        if (score > best) { best = score; wall = block; }
    }
    return wall;
}

/* A block to follow `previous`, away from the room; `left` is its neighbor or -1. -1 = none has ever been seen there. */
static int pick_rock(int previous, int left, Side side, const bool *nearby, unsigned *seed)
{
    enum { NEARBY_AND_BESIDE, NEARBY, ANY, ATTEMPTS };                      /* less and less choosy */

    for (int attempt = NEARBY_AND_BESIDE; attempt < ATTEMPTS; attempt++) {
        int weight[MAX_BLOCKS] = { 0 }, total = 0;
        for (int i = 0; i < known.rocks; i++) {
            int block = known.rock_list[i];
            if (attempt != ANY && !nearby[block]) continue;
            int seen = side == BELOW ? known.on_top_of[previous][block] : known.on_top_of[block][previous];
            weight[i] = smaller(seen, MAX_WEIGHT);
            if (attempt == NEARBY_AND_BESIDE && left >= 0) weight[i] *= smaller(known.beside[left][block], MAX_WEIGHT);
            total += weight[i];
        }
        if (!total) continue;

        *seed = (*seed * 5u + 0x33u) & 0xFFu;                               /* the same small random numbers on every run */
        int pick = (int)(*seed * (unsigned)total >> 8);
        for (int i = 0; i < known.rocks; i++)
            if ((pick -= weight[i]) < 0) return known.rock_list[i];
    }
    return -1;
}

/* rows[0] is next to the room */
static void continue_rock(int number, Side side, int rows[STRIP_ROWS][COLUMNS])
{
    const RoomPlan *plan = &known.room[number];
    const int *previous = plan->block[side == BELOW ? ROWS - 1 : 0];
    const bool opening = side == BELOW ? plan->open_bottom : plan->open_top;
    const int wall = plain_wall(plan), first_near_row = side == BELOW ? ROWS - STRIP_ROWS : 0;
    unsigned seed = (unsigned)(number * 37 + (int)side * 11 + area_bank(known.area) * 5 + 1) & 0xFFu;
    bool nearby[MAX_BLOCKS] = { false };

    for (int y = 0; y < STRIP_ROWS; y++)
        for (int x = 0; x < COLUMNS; x++) nearby[plan->block[first_near_row + y][x]] = true;

    for (int y = 0; y < STRIP_ROWS; previous = rows[y++])
        for (int x = 0; x < COLUMNS; x++) {
            if (opening || known.lava[previous[x]]) { rows[y][x] = previous[x]; continue; }     /* straight on */
            int left = x && known.rock[rows[y][x - 1]] ? rows[y][x - 1] : -1;
            int block = pick_rock(previous[x], left, side, nearby, &seed);
            rows[y][x] = block < 0 ? wall : block;
        }
}

/* ---- the next room ---- */
/* walls or doors on both sides, so the game can scroll through it up and down */
static bool can_scroll_vertically(int number)
{
    const RoomPlan *plan = &known.room[number];
    if (number == LIFT_ROOM) return true;
    if (plan->open_left || plan->open_right) return false;
    if (plan->door_left || plan->door_right || plan->open_top || plan->open_bottom) return true;
    for (int y = 0; y < ROWS; y++)                                          /* solid rock can be part of a shaft, */
        for (int x = 0; x < COLUMNS; x++)                                   /* a walled-up corridor can't */
            if (known.empty[plan->block[y][x]]) return false;
    return true;
}

static bool connected(int number, int next, Side side)
{
    if (number == LIFT_ROOM || next == LIFT_ROOM) return true;
    if (!can_scroll_vertically(number) || !can_scroll_vertically(next)) return false;
    /* open on either side of the border: the shaft goes on, or there is a hidden way through */
    const RoomPlan *here = &known.room[number], *there = &known.room[next];
    return side == BELOW ? here->open_bottom || there->open_top : here->open_top || there->open_bottom;
}

bool make_strip(int x, int y, Side side, StripBlocks strip)
{
    int number = room_on_map(x, y), next_y = side == BELOW ? y + 1 : y - 1, rows[STRIP_ROWS][COLUMNS];
    bool real = is_in_area(known.area, x, next_y) && connected(number, room_on_map(x, next_y), side);

    if (real) {
        const RoomPlan *next = &known.room[room_on_map(x, next_y)];
        memcpy(rows, next->block[side == BELOW ? 0 : ROWS - STRIP_ROWS], sizeof rows);
    } else {
        continue_rock(number, side, rows);
    }
    for (int row = 0; row < STRIP_ROWS; row++) {
        const int *source = rows[!real && side == ABOVE ? STRIP_ROWS - 1 - row : row];
        for (int column = 0; column < COLUMNS; column++) strip[row][column] = known.block[source[column]];
    }
    return real;
}
