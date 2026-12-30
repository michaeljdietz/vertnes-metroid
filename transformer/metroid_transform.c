/* metroid_transform 1.0.0 - makes Metroid (NES, USA) a tall-screen game for the nes_vert core.
 *
 *   cc -O2 -o metroid_transform metroid_transform.c
 *   ./metroid_transform "Metroid (U).nes" "Metroid (Vert).nes"
 *
 * The game shows one 256x240 room, or two while it scrolls. The tall view is 256x344: 52 lines
 * above and 52 below. Nothing in those lines is copied from leftover video memory:
 *   - shafts:    the real rooms above and below, read from the world map
 *   - corridors: the ceiling and floor go on, block by block, the way the same blocks sit next
 *                to each other in the area's own rooms; lava and openings go straight on
 * All of it is worked out here and stored as "strips" in new banks; runtime.s only shows them.
 *
 * ROM layout (16 banks of 16 KB): 0-6 original, 7 runtime + tables, 8-14 strips, 15 = the
 * original fixed bank with the hooks below.
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "runtime_bin.h"

#define PRG0      0x20000u
#define NAREA     5
#define PER_BANK  51u
#define FIRST_SB  8u
#define NSB       7u
#define FILLBIT   0x80u

static unsigned char rom[PRG0], out[0x40000];
static const char *const area_name[NAREA] = { "Brinstar", "Norfair", "Kraid", "Tourian", "Ridley" };
static const int area_bank[NAREA] = { 1, 2, 4, 3, 5 };   /* in the order of the game's InArea value */

static void die(const char *m) { fprintf(stderr, "ERROR: %s\n", m); exit(1); }

/* ---- reading the original ------------------------------------------------------------- */
static unsigned rd(int b, unsigned a) { return rom[a < 0xC000u ? (unsigned)b * 0x4000u + a - 0x8000u : 7u * 0x4000u + a - 0xC000u]; }
static unsigned rdw(int b, unsigned a) { return rd(b, a) | rd(b, a + 1) << 8; }
static int map_at(int x, int y) { if (x < 0 || x > 31 || y < 0 || y > 31) return -1; { int v = rom[0x253E + y * 32 + x]; return v == 0xFF ? -1 : v; } }

typedef struct { unsigned char t[4], pal; } block;                   /* 2x2 tiles and their palette */
typedef struct { block m[15][16]; int door_l, door_r; } room;
static int nrooms(int b) { return (int)(rdw(b, 0x959C) - rdw(b, 0x959A)) / 2; }

static void decode(int b, int n, room *r) {
    unsigned rt = rdw(b, 0x959A), st = rdw(b, 0x959C), mc = rdw(b, 0x959E), p = rdw(b, rt + 2u * (unsigned)n), pal = rd(b, p++);
    memset(r, 0, sizeof *r);
    for (int y = 0; y < 15; y++) for (int x = 0; x < 16; x++) { memset(r->m[y][x].t, 0xFF, 4); r->m[y][x].pal = pal & 3u; }
    for (;;) {
        unsigned v = rd(b, p);
        if (v == 0xFF) return;
        if (v == 0xFD) break;
        if (v == 0xFE) { p++; continue; }
        unsigned s = rdw(b, st + 2u * rd(b, p + 1)), op = rd(b, p + 2);
        int y = (int)(v >> 4), x0 = (int)(v & 15u);
        for (; rd(b, s) != 0xFF; y++) {
            unsigned h = rd(b, s), len = (h & 15u) ? (h & 15u) : 16u; int x = x0 + (int)(h >> 4), yy = y;
            if (x > 15) { x -= 16; yy++; }                           /* the game's pointer runs on into the next row */
            for (unsigned k = 0; k < len && yy < 15; k++) {
                unsigned m = rd(b, s + 1 + k) * 4u;
                for (unsigned q = 0; q < 4; q++) r->m[yy][x].t[q] = (unsigned char)rd(b, mc + ((m + q) & 0xFFu));
                if (op != pal) r->m[yy][x].pal = op & 3u;
                if (++x == 16) break;
            }
            s += 1 + len;
        }
        p += 3;
    }
    for (p++; rd(b, p) != 0xFF;) {
        unsigned t = rd(b, p) & 15u;
        if (t == 2) { if (rd(b, p + 1) >> 4 == 0xB) r->door_l = 1; else if (rd(b, p + 1) >> 4 == 0xA) r->door_r = 1; }
        if (t == 1 || t == 7) p += 3; else if (t == 2 || t == 4) p += 2; else if (t == 6) p++; else break;
    }
}

/* background tiles of an area, put together from the game's own graphics list */
static unsigned char chr[4096];
static void load_chr(int b) {
    /* the loaders are runs of  LDY #n / JSR $C7AB  that end with  LDY #n / JMP $C7AB */
    static const unsigned bankinit[6] = { 0, 0xC552, 0xC583, 0xC590, 0xC5B6, 0xC5C3 };
    unsigned a = 0;
    memset(chr, 0, sizeof chr);
    for (unsigned p = bankinit[b]; p < bankinit[b] + 0x30u; p++) {   /* the jump at the end of the bank's start code */
        unsigned t = rdw(7, p + 1);
        if ((rd(7, p) == 0x4C || rd(7, p) == 0x20) && t >= 0xC604 && t < 0xC6D6 && rd(7, t) == 0xA0 && rd(7, t + 2) == 0x20) { a = t; break; }
    }
    if (!a) die("graphics loader not found");
    for (;; a += 5) {
        unsigned e = 0xC6E0u + 7u * rd(7, a + 1), bk = rd(7, e), src = rdw(7, e + 1), dst = rdw(7, e + 3), n = rdw(7, e + 5);
        for (unsigned i = 0; i < n; i++) if (dst + i >= 0x1000 && dst + i < 0x2000) chr[dst + i - 0x1000] = (unsigned char)rd((int)bk, src + i);
        if (rd(7, a + 2) == 0x4C) break;
    }
}

/* ---- which areas can be active while map screen x,y is on view (bit = InArea value) ---- */
static unsigned owners(int x, int y) {
    enum { B = 1, N = 2, K = 4, T = 8, R = 16 };
    if (x == 3 && y == 3) return B | T;                              /* the four lifts belong to both sides */
    if (x == 22 && y == 12) return B | N;
    if (x == 7 && y == 19) return B | K;
    if (x == 25 && y == 23) return N | R;
    if (y <= 2) return B;
    if ((x == 1 && y <= 11) || (x == 3 && y >= 4 && y <= 7) || (x >= 4 && x <= 10 && y == 7) || (x == 10 && y >= 8 && y <= 11) || (x >= 2 && x <= 9 && y == 11)) return T;
    if (y <= 8) return B;
    if (x <= 12) return (y <= 15 || (x == 6 && y <= 19) || (x == 7 && y == 18)) ? B : K;
    if ((x == 13 && y <= 12) || (x >= 18 && x <= 22 && (y == 9 || y == 10)) || (x >= 14 && x <= 22 && y == 11)) return B;
    if (y <= 22 || (y == 23 && (x == 17 || x == 24 || x == 30))) return N;
    return R;
}

/* ---- blocks as numbers, and what the area's rooms teach about them --------------------- */
#define MAXB 256
static block blk[MAXB]; static int nblk;
static int V[MAXB][MAXB], H[MAXB][MAXB], N[MAXB], isblank[MAXB], has255[MAXB], lava[MAXB], door[MAXB], ok[MAXB];
static int okl[MAXB], nok;
static int id_of(const block *q) {
    for (int i = 0; i < nblk; i++) if (!memcmp(&blk[i], q, sizeof *q)) return i;
    if (nblk == MAXB) die("too many different blocks");
    blk[nblk] = *q; return nblk++;
}
typedef struct { int g[15][16]; int open_t, open_b, side_l, side_r, dl, dr, used; } groom;
static groom G[64];
static int B5[MAXB];

static void learn(int a) {
    int b = area_bank[a], nr = nrooms(b);
    nblk = 0; memset(G, 0, sizeof G); memset(V, 0, sizeof V); memset(H, 0, sizeof H); memset(N, 0, sizeof N); memset(door, 0, sizeof door); memset(B5, 0, sizeof B5);
    for (int y = 0; y < 32; y++) for (int x = 0; x < 32; x++) if (map_at(x, y) >= 0 && owners(x, y) >> a & 1u) { if (map_at(x, y) >= nr) die("map screen outside its area"); G[map_at(x, y)].used = 1; }
    for (int n = 0; n < nr; n++) {
        room r; decode(b, n, &r); groom *g = &G[n];
        for (int y = 0; y < 15; y++) for (int x = 0; x < 16; x++) g->g[y][x] = id_of(&r.m[y][x]);
        g->dl = r.door_l; g->dr = r.door_r;
    }
    for (int i = 0; i < nblk; i++) { isblank[i] = 1; has255[i] = 0; for (int q = 0; q < 4; q++) { if (blk[i].t[q] != 0xFF) isblank[i] = 0; else has255[i] = 1; } }
    for (int n = 0; n < nr; n++) {
        groom *g = &G[n];
        for (int x = 0; x < 16; x++) { g->open_t |= isblank[g->g[0][x]]; g->open_b |= isblank[g->g[14][x]]; }
        for (int y = 2; y < 13; y++) { g->side_l |= isblank[g->g[y][0]]; g->side_r |= isblank[g->g[y][15]]; }   /* a gap at the very top is no way out */
        if (!g->used) continue;
        for (int y = 0; y < 15; y++) for (int x = 0; x < 16; x++) { N[g->g[y][x]]++; if (y < 14) V[g->g[y][x]][g->g[y + 1][x]]++; if (x < 15) H[g->g[y][x]][g->g[y][x + 1]]++; }
        for (int x = 0; x < 16; x++) { int c = 0; for (int k = 0; k < 16; k++) c += g->g[14][k] == g->g[14][x]; if (c >= 5) B5[g->g[14][x]]++; }
        for (int y = 5; y < 8; y++) { if (g->dl) door[g->g[y][0]] = 1; if (g->dr) door[g->g[y][15]] = 1; }
    }
    nok = 0;
    for (int i = 0; i < nblk; i++) {
        int c[4] = { 0, 0, 0, 0 }, thin = 0;
        for (int q = 0; q < 4; q++) {
            int z = 0;
            for (int y = 0; y < 8; y++) for (int x = 0; x < 8; x++) { const unsigned char *t = chr + blk[i].t[q] * 16; int v = (t[y] >> x & 1) | (t[y + 8] >> x & 1) << 1; c[v]++; z += v != 0; }
            if (z * 100 <= 64 * 12) thin = 1;
        }
        int top = c[1] > c[2] ? c[1] : c[2]; if (c[3] > top) top = c[3];
        lava[i] = !has255[i] && B5[i] && V[i][i] == 0 && top * 100 > 256 * 70 && c[0] * 100 < 256 * 12;  /* one flat colour along the bottom, never stacked */
        ok[i] = !has255[i] && !lava[i] && !door[i] && !thin && N[i] >= 6;
        if (ok[i]) okl[nok++] = i;
    }
}

/* rooms the game can scroll through up and down: walls or doors on both sides (room 1 = lift shaft in every area) */
static int climbs(int n) {
    const groom *g = &G[n]; int rock = 1;
    if (n == 1) return 1;
    if (g->side_l || g->side_r) return 0;
    for (int y = 0; y < 15; y++) for (int x = 0; x < 16; x++) rock &= !isblank[g->g[y][x]];
    return g->dl || g->dr || g->open_t || g->open_b || rock;         /* else: a corridor with both ends walled up */
}
static int mn(int a, int b) { return a < b ? a : b; }

/* side 0 = above, 1 = below; s[0] is the row next to the room */
static void fill(int a, int n, int side, int s[4][16]) {
    const groom *g = &G[n]; const int *e = g->g[side ? 14 : 0], *prev = e; int anyblank = 0, near[MAXB] = { 0 };
    unsigned seed = (unsigned)(n * 37 + side * 11 + area_bank[a] * 5 + 1) & 255u;
    for (int x = 0; x < 16; x++) anyblank |= isblank[e[x]];
    for (int y = side ? 11 : 0; y < (side ? 15 : 4); y++) for (int x = 0; x < 16; x++) near[g->g[y][x]] = 1;
    int wall = okl[0]; long best = -1;
    for (int i = 0; i < nok; i++) { long c = 0; int q = okl[i]; for (int y = 0; y < 15; y++) for (int x = 0; x < 16; x++) c += g->g[y][x] == q; c = V[q][q] ? c * 1000 + V[q][q] : 0; if (c > best) { best = c; wall = q; } }
    for (int k = 0; k < 4; k++, prev = s[k - 1]) for (int x = 0; x < 16; x++) {
        int p = prev[x], w[MAXB], t = 0;
        if (isblank[p] || lava[p] || anyblank) { s[k][x] = p; continue; }
        for (int pass = 0; pass < 3 && !t; pass++) for (int i = 0; i < nok; i++) {
            int q = okl[i], v = side ? V[p][q] : V[q][p], h = 1; w[i] = 0;
            if (pass < 2 && !near[q]) continue;
            if (pass == 0 && x && ok[s[k][x - 1]]) h = mn(H[s[k][x - 1]][q], 12);
            t += w[i] = mn(v, 12) * h;
        }
        if (!t) { s[k][x] = wall; continue; }
        seed = (seed * 5u + 0x33u) & 255u;
        int r = (int)(seed * (unsigned)t >> 8), i = 0;
        for (; i < nok; i++) { r -= w[i]; if (r < 0) break; }
        s[k][x] = okl[i];
    }
}

/* ---- strips --------------------------------------------------------------------------- */
typedef struct { unsigned char t[256], a[64]; } strip;                /* 8 tile rows, top row first; palettes per block */
static strip S[PER_BANK * NSB]; static unsigned nstrip;
static unsigned add_strip(int s[4][16]) {
    strip z;
    for (int k = 0; k < 4; k++) for (int x = 0; x < 16; x++) {
        const block *q = &blk[s[k][x]];
        z.t[k * 64 + x * 2] = q->t[0]; z.t[k * 64 + x * 2 + 1] = q->t[1]; z.t[k * 64 + 32 + x * 2] = q->t[2]; z.t[k * 64 + 33 + x * 2] = q->t[3]; z.a[k * 16 + x] = q->pal;
    }
    for (unsigned i = 0; i < nstrip; i++) if (!memcmp(&S[i], &z, sizeof z)) return i;
    if (nstrip == PER_BANK * NSB) die("strip space is full");
    S[nstrip] = z; return nstrip++;
}

/* returns 1 when the strip is the real neighbouring room */
static int make_strip(int a, int x, int y, int side, unsigned *id) {
    int n = map_at(x, y), yy = side ? y + 1 : y - 1, v = map_at(x, yy), s[4][16], real = 0;
    if (v >= 0 && (owners(x, yy) >> a & 1u)) {
        const groom *g = &G[n];
        /* open on either side of the border: a shaft goes on, or a hidden way through the floor or ceiling */
        real = (climbs(n) && climbs(v) && (side ? g->open_b || G[v].open_t : g->open_t || G[v].open_b)) || v == 1 || n == 1;
    }
    if (real) { for (int k = 0; k < 4; k++) memcpy(s[k], G[v].g[side ? k : 11 + k], sizeof s[k]); }
    else {
        int f[4][16]; fill(a, n, side, f);
        for (int k = 0; k < 4; k++) memcpy(s[k], f[side ? k : 3 - k], sizeof s[k]);
    }
    *id = add_strip(s); return real;
}

/* ---- patches in the fixed bank ---------------------------------------------------------- */
static void patch(unsigned addr, const char *was, int nwas, int op, unsigned to, int nops) {
    unsigned char *p = out + 15u * 0x4000u + addr - 0xC000u;
    if (memcmp(p, was, (size_t)nwas)) { fprintf(stderr, "ERROR: unexpected code at $%04X\n", addr); exit(1); }
    p[0] = (unsigned char)op; p[1] = (unsigned char)to; p[2] = (unsigned char)(to >> 8);
    for (int i = 0; i < nops; i++) p[3 + i] = 0xEA;
}
static unsigned crc32(const unsigned char *d, size_t n) { unsigned c = ~0u; while (n--) { c ^= *d++; for (int k = 0; k < 8; k++) c = c >> 1 ^ (0xEDB88320u & (0u - (c & 1u))); } return ~c; }

int main(int argc, char **argv) {
    unsigned char hdr[16]; FILE *f;
    if (argc != 3) { fprintf(stderr, "usage: %s \"Metroid (U).nes\" \"Metroid (Vert).nes\"\n", argv[0]); return 1; }
    if (!(f = fopen(argv[1], "rb"))) die("cannot open the original ROM");
    if (fread(hdr, 1, 16, f) != 16 || memcmp(hdr, "NES\x1A", 4)) die("not an .nes file");
    if (fread(rom, 1, PRG0, f) != PRG0) die("file is too short for Metroid");
    fclose(f);
    if (crc32(rom, PRG0) != 0x70080810u) die("this is not Metroid (USA) (program CRC should be 70080810)");

    memcpy(out, rom, 7u * 0x4000u);
    memset(out + 7u * 0x4000u, 0xFF, 8u * 0x4000u);
    memcpy(out + 15u * 0x4000u, rom + 7u * 0x4000u, 0x4000u);
    unsigned char *b7 = out + 7u * 0x4000u;
    memcpy(b7, rt_ram, sizeof rt_ram); memcpy(b7 + 0x0A00, rt_b7, sizeof rt_b7);

    { int s[4][16]; block e = { { 255, 255, 255, 255 }, 0 }; nblk = 0; id_of(&e); memset(s, 0, sizeof s); add_strip(s); }   /* strip 0 = empty */
    memset(b7 + 0x1000, 0, NAREA * 1024u + NAREA * 1024u);
    for (int a = 0; a < NAREA; a++) {
        unsigned char *cell = b7 + 0x1000 + a * 1024, *tab = b7 + 0x2400 + a * 1024; int n = 0, real = 0;
        tab[0] = tab[512] = FIRST_SB | FILLBIT;
        load_chr(area_bank[a]); learn(a);
        for (int y = 0; y < 32; y++) for (int x = 0; x < 32; x++) {
            if (map_at(x, y) < 0 || !(owners(x, y) >> a & 1u)) continue;
            if (++n > 255) die("too many screens in one area");
            cell[y * 32 + x] = (unsigned char)n;
            for (int side = 0; side < 2; side++) {
                unsigned id; int r = make_strip(a, x, y, side, &id); real += r;
                tab[side * 512 + n] = (unsigned char)((FIRST_SB + id / PER_BANK) | (r ? 0u : FILLBIT)); tab[side * 512 + 256 + n] = (unsigned char)(id % PER_BANK);
            }
        }
        printf("  %-9s %3d screens: %3d edges show the real room, %3d go on as rock, lava or open space\n", area_name[a], n, real, 2 * n - real);
    }
    for (unsigned i = 0; i < nstrip; i++) {
        unsigned char *b = out + (FIRST_SB + i / PER_BANK) * 0x4000u; unsigned k = i % PER_BANK;
        memcpy(b + k * 256u, S[i].t, 256); memcpy(b + 0x3300u + k * 64u, S[i].a, 64);
    }
    printf("  %u of %u strips used\n", nstrip, PER_BANK * NSB);

    /* power-on: copy the runtime to cartridge RAM. Goes where the unused save-game code was. */
    {
        unsigned char *p = out + 15u * 0x4000u + 0xA35u; int n = 0;
        static const unsigned char pre[] = { 0x48, 0x48, 0x20, 0x96, 0xCA };
        const unsigned char pages = (unsigned char)((sizeof rt_ram + 255) / 256);
        const unsigned char code[] = { 0xA9,2, 0x8D,0x0E,0x41, 0xA9,7, 0x20,0xFA,0xC4, 0xA9,0, 0x85,0, 0x85,2, 0xA9,0x80, 0x85,1, 0xA9,0x74, 0x85,3, 0xA2,pages, 0xA0,0,
            0xB1,0, 0x91,2, 0xC8, 0xD0,0xF9, 0xE6,1, 0xE6,3, 0xCA, 0xD0,0xF2, 0xA9,0, 0x8D,0x0E,0x41, 0x20,0xFA,0xC4, 0x4C,0x58,0xC1 };
        if (memcmp(p, pre, sizeof pre)) die("unexpected code at $CA35");
        for (; n < (int)sizeof code; n++) p[n] = code[n];
    }
    patch(0xC084, "\x20\x58\xC1", 3, 0x20, 0xCA35, 0);
    patch(0xC0E4, "\xA9\x02\x8D\x14\x40", 5, 0x20, RT_DmaHook, 2);
    patch(0xC0FD, "\x20\x9A\xC2", 3, 0x20, RT_NmiHook, 0);
    patch(0xCB2D, "\x20\x45\xF3", 3, 0x20, RT_WorldHook, 0);
    patch(0xCB45, "\x20\x3B\xF9", 3, 0x20, RT_ShotHook, 0);
    patch(0xCB57, "\x20\xC1\xE0", 3, 0x20, RT_HudHook, 0);
    patch(0xDF15, "\xE8\xE8\xE8\xE8", 4, 0x20, RT_PartHook, 1);
    patch(0xDFDF, "\xA2\x01\xA5", 3, 0x4C, RT_VisHook, 0);
    patch(0xF351, "\x86\x4B\xBC\xF4\x6A", 5, 0x4C, RT_EnHook, 2);
    patch(0xEC9B, "\xA6\x49\xCA\xA0\x00", 5, 0x20, RT_RoomHook, 2);
    patch(0xEB11, "\x20\x7A\xEB", 3, 0x20, RT_SlotHook, 0);

    hdr[4] = 16; hdr[5] = 0;
    if (!(f = fopen(argv[2], "wb")) || fwrite(hdr, 1, 16, f) != 16 || fwrite(out, 1, sizeof out, f) != sizeof out || fclose(f)) die("cannot write the new ROM");
    printf("  wrote %s (%u bytes, program CRC %08X)\n", argv[2], (unsigned)(sizeof out + 16), crc32(out, sizeof out));
    return 0;
}
