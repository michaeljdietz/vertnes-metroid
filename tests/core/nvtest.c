/* The real nes_vert core, built as one piece with windows for the tests. No change to its code.
 * gcc -O2 -fPIC -shared -I$CORE/include -I$CORE/src -o testcore.so nvtest.c   (or `make testcore`) */
#include <stdlib.h>
#include "sha1.c"
#include "axrom.c"
#include "nes_ppu.c"
#include "nes_vert_ext.c"
#include "nes_apu.c"
int nvt_core=1, nv_fast; uint8_t nv_zp[256], nv_rooms[0x800], nv_chr[8192], nv_pal[32], nv_nt[4][1024], nv_bgix[344*256], nv_ix[344*256]; int nvl_n, nvl_q[128][4];
static ww_axrom_t *M; static uint8_t n_zp[256], n_rooms[0x800]; static uint8_t t_oam[256]; static int t_on, t_bg; static nv_ext_state_t t_v; static ww_ppu_t t_p; static uint32_t t_native[240*256], t_out[344*256];
static void nvt_write(nv_ext_state_t *v, uint16_t a, uint8_t x) { nes_vert_ext_write(v, a, x); if (a == 0x4100u) { memcpy(n_zp, M->wram, 256); memcpy(n_rooms, M->cart_ram, 0x800); } }
#define nes_vert_ext_write nvt_write
#include "nes_cpu.c"
#undef nes_vert_ext_write
static void nvt_compose(nv_ext_state_t *v, const ww_ppu_t *p, const ww_axrom_t *m, const uint32_t *n, uint32_t *o) {
    memcpy(nv_zp, n_zp, 256); memcpy(nv_rooms, n_rooms, 0x800);   /* this picture shows what the last blanking period set up */
    t_v = *v; t_p = *p; memcpy(t_native, n, sizeof t_native); memcpy(nv_chr, m->chr_ram, 8192); memcpy(t_oam, m->oam, 256); memcpy(nv_pal, p->palette, 32);
    for (int i = 0; i < 4; i++) memcpy(nv_nt[i], m->ciram + ww_nametable_offset(m, i), 1024);
    t_on = v->ctrl & 1; t_bg = p->mask & 8; nvl_n = v->spr_count;
    for (int i = 0; i < nvl_n; i++) { nvl_q[i][0] = v->spr_queue[i].x; nvl_q[i][1] = v->spr_queue[i].y; nvl_q[i][2] = v->spr_queue[i].tile; nvl_q[i][3] = v->spr_queue[i].attr; }
    nes_vert_ext_compose(v, p, m, n, o);
}
#define nes_vert_ext_compose nvt_compose
#include "libretro_core.c"
#undef nes_vert_ext_compose
static uint8_t canon(uint32_t c) { static int last; if ((ww_ppu_nes_color(last) & 0xFFFFFF) == (c & 0xFFFFFF)) return last; for (int i = 0; i < 64; i++) if ((ww_ppu_nes_color(i) & 0xFFFFFF) == (c & 0xFFFFFF)) return last = i; return 63; }
uint8_t nvt_canon(int i) { for (int k = 0; k < 64; k++) if (ww_ppu_nes_color(k) == ww_ppu_nes_color(i)) return k; return i; }
void nv_render(void) { /* picture without sprites, and the picture as shown */
    if (t_on) { ww_ppu_t p = t_p; p.mask &= ~0x10; nes_vert_ext_compose(&t_v, &p, &g_mapper, t_native, t_out); for (int i = 0; i < 344 * 256; i++) nv_bgix[i] = canon(t_out[i]); }
    for (int i = 0; i < 344 * 256; i++) nv_ix[i] = canon(g_fb[i]);
}
int nv_is_on(void) { return t_on; } int nv_bg_on(void) { return t_bg; } void nv_install(void) { }
static void hook(void *q, void *x) { static uint64_t last; ww_cpu_t *c = q; (void)x; static unsigned n; if (nv_fast && c->cycles > last && c->cycles < last + 600) c->cycles = last + (++n % 8u == 0); last = c->cycles; }
void nvt_ready(void) { M = &g_mapper; g_cpu.pc_hook = hook; }
void *nvt_ptr(int w) { return w == 0 ? (void *)g_mapper.wram : w == 1 ? (void *)g_mapper.cart_ram : (void *)t_oam; }
int nvt_peek(int a) { return a < 0x2000 ? g_mapper.wram[a & 2047] : a < 0x8000 ? g_mapper.cart_ram[a & 0x1FFF] : ww_axrom_read_prg(&g_mapper, a); }
void nvt_poke(int a, int v) {
    if (a < 0x2000) g_mapper.wram[a & 2047] = v; else if (a < 0x8000) g_mapper.cart_ram[a & 0x1FFF] = v;
    else g_mapper.prg_rom[(a < 0xC000 ? g_mapper.mmc1_prg : g_mapper.prg_size / 16384 - 1) * 16384u + (a & 0x3FFF)] = v;
}
#define MS (sizeof g_mapper - offsetof(ww_axrom_t, prg_size))
int nvt_size(void) { return MS + sizeof g_ppu + sizeof g_cpu + sizeof g_vert_ext; }
void nvt_save(uint8_t *b, int in) {
    void *p[4] = { (uint8_t *)&g_mapper + offsetof(ww_axrom_t, prg_size), &g_ppu, &g_cpu, &g_vert_ext }; size_t n[4] = { MS, sizeof g_ppu, sizeof g_cpu, sizeof g_vert_ext };
    for (int i = 0; i < 4; b += n[i++]) { if (in) memcpy(p[i], b, n[i]); else memcpy(b, p[i], n[i]); }
}
