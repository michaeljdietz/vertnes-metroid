/* The real vertical NES core, built as one piece with windows for the tests. Its code is not changed.
 *
 *   cc -O2 -fPIC -shared -I$CORE/include -I$CORE/src -o testcore.so testcore.c     (or `make testcore`)
 *
 * The tests talk to it through the usual libretro calls plus the tc_ functions and arrays below.
 */
#include <stdlib.h>

#include "axrom.c"
#include "nes_apu.c"
#include "nes_ppu.c"
#include "nes_vert_ext.c"
#include "sha1.c"

#define NATIVE_PIXELS (256 * 240)
#define TALL_PIXELS   (256 * 344)

/* ---- what the last picture was made from ---- */
uint8_t tc_zero_page[256], tc_room_buffers[0x800];
uint8_t tc_chr[8192], tc_palette[32], tc_nametables[4][1024], tc_oam[256];
int tc_extra_sprite_count, tc_extra_sprites[128][4];                /* x, y, tile, attributes */
int tc_tall_on;
/* ---- filled by tc_render(), as NES color numbers ---- */
uint8_t tc_background[TALL_PIXELS], tc_picture[TALL_PIXELS];
/* ---- 1 = the processor is never short of time, so two games can be compared frame by frame ---- */
int tc_no_slowdown;

static ww_axrom_t *mapper;
static uint8_t next_zero_page[256], next_room_buffers[0x800];
static nv_ext_state_t shown_ext;
static ww_ppu_t shown_ppu;
static uint32_t shown_native[NATIVE_PIXELS], scratch[TALL_PIXELS];

/* The game writes $4100 once per vertical blank. The memory at that moment belongs to the picture after it. */
static void spy_ext_write(nv_ext_state_t *ext, uint16_t address, uint8_t value)
{
    nes_vert_ext_write(ext, address, value);
    if (address == 0x4100u) {
        memcpy(next_zero_page, mapper->wram, sizeof next_zero_page);
        memcpy(next_room_buffers, mapper->cart_ram, sizeof next_room_buffers);
    }
}
#define nes_vert_ext_write spy_ext_write
#include "nes_cpu.c"
#undef nes_vert_ext_write

static void spy_compose(nv_ext_state_t *ext, const ww_ppu_t *ppu, const ww_axrom_t *m,
                        const uint32_t *native, uint32_t *out)
{
    memcpy(tc_zero_page, next_zero_page, sizeof tc_zero_page);
    memcpy(tc_room_buffers, next_room_buffers, sizeof tc_room_buffers);
    memcpy(tc_chr, m->chr_ram, sizeof tc_chr);
    memcpy(tc_palette, ppu->palette, sizeof tc_palette);
    memcpy(tc_oam, m->oam, sizeof tc_oam);
    for (int i = 0; i < 4; i++) memcpy(tc_nametables[i], m->ciram + ww_nametable_offset(m, i), 1024);

    tc_extra_sprite_count = ext->spr_count;
    for (int i = 0; i < tc_extra_sprite_count; i++) {
        tc_extra_sprites[i][0] = ext->spr_queue[i].x;
        tc_extra_sprites[i][1] = ext->spr_queue[i].y;
        tc_extra_sprites[i][2] = ext->spr_queue[i].tile;
        tc_extra_sprites[i][3] = ext->spr_queue[i].attr;
    }
    tc_tall_on = ext->ctrl & 1;
    shown_ext = *ext;
    shown_ppu = *ppu;
    memcpy(shown_native, native, sizeof shown_native);

    nes_vert_ext_compose(ext, ppu, m, native, out);
}
#define nes_vert_ext_compose spy_compose
#include "libretro_core.c"
#undef nes_vert_ext_compose

/* ---- pictures ---- */
/* NES colors that look the same count as one: the lowest number with that color. */
uint8_t tc_same_color(int color)
{
    for (int i = 0; i < 64; i++)
        if (ww_ppu_nes_color(i) == ww_ppu_nes_color(color)) return (uint8_t)i;
    return (uint8_t)color;
}
uint32_t tc_rgb(int color) { return ww_ppu_nes_color(color) & 0xFFFFFFu; }

static uint8_t color_number(uint32_t rgb)
{
    static int last;
    if (tc_rgb(last) != (rgb & 0xFFFFFFu))
        for (last = 0; last < 63 && tc_rgb(last) != (rgb & 0xFFFFFFu); last++) { }
    return (uint8_t)last;
}
void tc_render(void)
{
    if (tc_tall_on) {
        ww_ppu_t without_sprites = shown_ppu;
        without_sprites.mask &= ~0x10;
        nes_vert_ext_compose(&shown_ext, &without_sprites, &g_mapper, shown_native, scratch);
        for (int i = 0; i < TALL_PIXELS; i++) tc_background[i] = color_number(scratch[i]);
    }
    for (int i = 0; i < TALL_PIXELS; i++) tc_picture[i] = color_number(g_fb[i]);
}

/* ---- processor time ---- */
static void before_instruction(void *cpu_pointer, void *unused)
{
    static uint64_t last_cycles;
    static unsigned count;
    ww_cpu_t *cpu = cpu_pointer;
    (void)unused;
    /* one cycle for every eight instructions; longer jumps are the wait for the next picture */
    if (tc_no_slowdown && cpu->cycles > last_cycles && cpu->cycles < last_cycles + 600)
        cpu->cycles = last_cycles + (++count % 8u == 0);
    last_cycles = cpu->cycles;
}

/* ---- memory ---- */
void tc_ready(void)                                                 /* call after retro_load_game */
{
    mapper = &g_mapper;
    g_cpu.pc_hook = before_instruction;
}
static size_t prg_offset(int address)
{
    size_t bank = address < 0xC000 ? g_mapper.mmc1_prg : g_mapper.prg_size / 0x4000u - 1u;
    return bank * 0x4000u + ((size_t)address & 0x3FFFu);
}
int tc_peek(int address)
{
    if (address < 0x2000) return g_mapper.wram[address & 0x7FF];
    if (address < 0x8000) return g_mapper.cart_ram[address & 0x1FFF];
    return ww_axrom_read_prg(&g_mapper, address);
}
void tc_poke(int address, int value)
{
    if (address < 0x2000) g_mapper.wram[address & 0x7FF] = (uint8_t)value;
    else if (address < 0x8000) g_mapper.cart_ram[address & 0x1FFF] = (uint8_t)value;
    else g_mapper.prg_rom[prg_offset(address)] = (uint8_t)value;
}

/* ---- saved states (the core itself has none) ---- */
static const struct { void *data; size_t size; } state_part[] = {
    { (uint8_t *)&g_mapper + offsetof(ww_axrom_t, prg_size), sizeof g_mapper - offsetof(ww_axrom_t, prg_size) },
    { &g_ppu, sizeof g_ppu },
    { &g_cpu, sizeof g_cpu },
    { &g_vert_ext, sizeof g_vert_ext },
};
#define STATE_PARTS (sizeof state_part / sizeof state_part[0])

size_t tc_state_size(void)
{
    size_t size = 0;
    for (size_t i = 0; i < STATE_PARTS; i++) size += state_part[i].size;
    return size;
}
void tc_state_save(uint8_t *buffer)
{
    for (size_t i = 0; i < STATE_PARTS; buffer += state_part[i++].size)
        memcpy(buffer, state_part[i].data, state_part[i].size);
}
void tc_state_load(const uint8_t *buffer)
{
    for (size_t i = 0; i < STATE_PARTS; buffer += state_part[i++].size)
        memcpy(state_part[i].data, buffer, state_part[i].size);
}
