/* Banks of the new ROM, 16 KB each: 0-6 original, 7 runtime and tables, 8-14 strips, 15 the original fixed
 * bank with hooks. runtime.s reads the tables and strips; the layouts have to match there.
 */
#include "convert.h"

#include <stdio.h>
#include <string.h>

#include "common.h"
#include "metroid.h"
#include "rock.h"
#include "runtime_bin.h"

enum { ORIGINAL_FIXED_BANK = 7, RUNTIME_BANK = 7, FIRST_STRIP_BANK = 8, STRIP_BANKS = 7, FIXED_BANK = 15 };

/* ---- strips ---- */
enum { STRIPS_PER_BANK = 51, MAX_STRIPS = STRIPS_PER_BANK * STRIP_BANKS, STRIP_PALETTES = 0x3300 };
typedef struct {
    unsigned char tiles[2 * STRIP_ROWS][2 * COLUMNS];
    unsigned char palettes[STRIP_ROWS][COLUMNS];
} Strip;

static Strip strips[MAX_STRIPS];
static int strip_count;

/* returns its number; the same strip is stored once */
static int store_strip(const StripBlocks blocks)
{
    Strip strip;
    for (int y = 0; y < STRIP_ROWS; y++)
        for (int x = 0; x < COLUMNS; x++) {
            const Block *block = &blocks[y][x];
            strip.tiles[2 * y][2 * x] = block->tile[0];
            strip.tiles[2 * y][2 * x + 1] = block->tile[1];
            strip.tiles[2 * y + 1][2 * x] = block->tile[2];
            strip.tiles[2 * y + 1][2 * x + 1] = block->tile[3];
            strip.palettes[y][x] = block->palette;
        }
    for (int i = 0; i < strip_count; i++)
        if (!memcmp(&strips[i], &strip, sizeof strip)) return i;
    if (strip_count == MAX_STRIPS) die("the space for strips is full");
    strips[strip_count] = strip;
    return strip_count++;
}

static void store_empty_strip(void)
{
    StripBlocks blocks;
    for (int y = 0; y < STRIP_ROWS; y++)
        for (int x = 0; x < COLUMNS; x++)
            blocks[y][x] = (Block){ { EMPTY_TILE, EMPTY_TILE, EMPTY_TILE, EMPTY_TILE }, 0 };
    store_strip(blocks);
}

static void write_strips(unsigned char *vertical)
{
    for (int i = 0; i < strip_count; i++) {
        const Strip *strip = &strips[i];
        unsigned char *bank = vertical + (FIRST_STRIP_BANK + i / STRIPS_PER_BANK) * BANK_SIZE;
        size_t index = (size_t)(i % STRIPS_PER_BANK);
        memcpy(bank + index * sizeof strip->tiles, strip->tiles, sizeof strip->tiles);
        memcpy(bank + STRIP_PALETTES + index * sizeof strip->palettes, strip->palettes, sizeof strip->palettes);
    }
}

/* ---- tables: map screen -> number within its area -> strips above and below ---- */
enum { SCREEN_NUMBERS = 0x1000, STRIP_TABLES = 0x2400, IS_ROCK = 0x80 };
typedef struct { unsigned char bank[256], index[256]; } StripTable;

static void write_area_tables(Area area, unsigned char *runtime_bank)
{
    unsigned char *numbers = runtime_bank + SCREEN_NUMBERS + (int)area * MAP_SIZE * MAP_SIZE;
    StripTable *table = (StripTable *)(runtime_bank + STRIP_TABLES) + 2 * (int)area;           /* [side] */
    int screens = 0, real_rooms = 0;

    memset(numbers, 0, MAP_SIZE * MAP_SIZE);
    memset(table, 0, 2 * sizeof *table);
    table[ABOVE].bank[0] = table[BELOW].bank[0] = FIRST_STRIP_BANK | IS_ROCK;   /* screen 0 = none */
    learn_area(area);
    for (int y = 0; y < MAP_SIZE; y++)
        for (int x = 0; x < MAP_SIZE; x++) {
            if (!is_in_area(area, x, y)) continue;
            if (++screens > 255) die("too many screens in %s", area_name(area));
            numbers[y * MAP_SIZE + x] = (unsigned char)screens;
            for (Side side = ABOVE; side <= BELOW; side++) {
                StripBlocks blocks;
                bool real = make_strip(x, y, side, blocks);
                int strip = store_strip(blocks);
                int bank = FIRST_STRIP_BANK + strip / STRIPS_PER_BANK;
                table[side].bank[screens] = (unsigned char)(real ? bank : bank | IS_ROCK);
                table[side].index[screens] = (unsigned char)(strip % STRIPS_PER_BANK);
                real_rooms += real;
            }
        }
    printf("  %-9s %3d screens: %3d edges show the real room, %3d go on as rock, lava or open space\n",
           area_name(area), screens, real_rooms, 2 * screens - real_rooms);
}

/* ---- changes in the original program ---- */
enum { NOP = 0xEA, JSR = 0x20, JMP = 0x4C };
typedef struct {
    unsigned address;
    int size;                                                               /* bytes replaced; the rest becomes NOPs */
    unsigned char before[5];                                                /* what must be there */
    int instruction;
    unsigned target;
} Hook;

enum { INSTALLER = 0xCA35 };                                                /* in the place of unused save-game code */
static const Hook hooks[] = {
    { 0xC084, 3, { 0x20, 0x58, 0xC1 },             JSR, INSTALLER },
    { 0xC0E4, 5, { 0xA9, 0x02, 0x8D, 0x14, 0x40 }, JSR, RT_DmaHook },
    { 0xC0FD, 3, { 0x20, 0x9A, 0xC2 },             JSR, RT_NmiHook },
    { 0xCB2D, 3, { 0x20, 0x45, 0xF3 },             JSR, RT_WorldHook },
    { 0xCB45, 3, { 0x20, 0x3B, 0xF9 },             JSR, RT_ShotHook },
    { 0xCB57, 3, { 0x20, 0xC1, 0xE0 },             JSR, RT_HudHook },
    { 0xDF15, 4, { 0xE8, 0xE8, 0xE8, 0xE8 },       JSR, RT_PartHook },
    { 0xDFDF, 3, { 0xA2, 0x01, 0xA5 },             JMP, RT_VisHook },
    { 0xEB11, 3, { 0x20, 0x7A, 0xEB },             JSR, RT_SlotHook },
    { 0xEC9B, 5, { 0xA6, 0x49, 0xCA, 0xA0, 0x00 }, JSR, RT_RoomHook },
    { 0xF351, 5, { 0x86, 0x4B, 0xBC, 0xF4, 0x6A }, JMP, RT_EnHook },
};

static unsigned char *expect(unsigned char *fixed_bank, unsigned address, const unsigned char *before, int size)
{
    unsigned char *place = fixed_bank + address - 0xC000u;
    if (memcmp(place, before, (size_t)size)) die("unexpected code at $%04X", address);
    return place;
}

static void write_hook(unsigned char *fixed_bank, const Hook *hook)
{
    unsigned char *place = expect(fixed_bank, hook->address, hook->before, hook->size);
    memset(place, NOP, (size_t)hook->size);
    place[0] = (unsigned char)hook->instruction;
    place[1] = (unsigned char)hook->target;
    place[2] = (unsigned char)(hook->target >> 8);
}

/* At power-on, copies the runtime from its bank to cartridge RAM. */
static void write_installer(unsigned char *fixed_bank)
{
    static const unsigned char before[] = { 0x48, 0x48, 0x20, 0x96, 0xCA };
    const unsigned char pages = (sizeof rt_ram + 255) / 256;
    const unsigned char code[] = {
        0xA9, 2, 0x8D, 0x0E, 0x41,                                          /* lda #2, sta $410E   take no processor time */
        0xA9, RUNTIME_BANK, 0x20, 0xFA, 0xC4,                               /* lda #7, jsr $C4FA   switch bank */
        0xA9, 0x00, 0x85, 0, 0x85, 2,                                       /* from ($00) = $8000 */
        0xA9, 0x80, 0x85, 1,
        0xA9, 0x74, 0x85, 3,                                                /* to ($02) = $7400 */
        0xA2, pages, 0xA0, 0,                                               /* ldx #pages, ldy #0 */
        0xB1, 0, 0x91, 2, 0xC8, 0xD0, 0xF9,                                 /* copy a page */
        0xE6, 1, 0xE6, 3, 0xCA, 0xD0, 0xF2,                                 /* next page */
        0xA9, 0, 0x8D, 0x0E, 0x41,                                          /* lda #0, sta $410E   normal time again */
        0x20, 0xFA, 0xC4,                                                   /* jsr $C4FA           bank 0 */
        0x4C, 0x58, 0xC1,                                                   /* jmp $C158           what the hook replaced */
    };
    memcpy(expect(fixed_bank, INSTALLER, before, sizeof before), code, sizeof code);
}

void convert(unsigned char *vertical)
{
    unsigned char *runtime_bank = vertical + RUNTIME_BANK * BANK_SIZE, *fixed_bank = vertical + FIXED_BANK * BANK_SIZE;

    memset(vertical, 0xFF, VERTICAL_SIZE);
    memcpy(vertical, original, ORIGINAL_FIXED_BANK * BANK_SIZE);
    memcpy(fixed_bank, original + ORIGINAL_FIXED_BANK * BANK_SIZE, BANK_SIZE);

    memcpy(runtime_bank, rt_ram, sizeof rt_ram);
    memcpy(runtime_bank + 0x0A00, rt_b7, sizeof rt_b7);
    memcpy(runtime_bank + 0x3800, rt_scenes, sizeof rt_scenes);
    store_empty_strip();
    for (Area area = BRINSTAR; area < AREAS; area++) write_area_tables(area, runtime_bank);
    write_strips(vertical);
    printf("  %d of %d strips used\n", strip_count, MAX_STRIPS);

    write_installer(fixed_bank);
    for (size_t i = 0; i < sizeof hooks / sizeof hooks[0]; i++) write_hook(fixed_bank, &hooks[i]);
}
