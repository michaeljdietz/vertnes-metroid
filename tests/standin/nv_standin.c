/* Stand-in for Michael's vertical core: same $4100-$4125 registers as nes_vert 3.0.2,
 * on top of fceumm (which has MMC1). Used only to develop and test the Metroid transformer. */
#include <string.h>
#include "fceu-types.h"
#include "fceu.h"
extern uint8_t NTARAM[0x800], PALRAM[0x20], SPRAM[0x100], PPU[4]; extern uint8_t *vnapage[4]; extern uint8_t *VPage[8];
extern uint32_t TempAddr; extern uint8_t XOffset;
int nv_turbo; extern uint8_t RAM[0x800]; uint8_t nv_zp[256]; uint8_t nv_rooms[0x800];
extern uint8_t *Page[32];
#define ROWS 16
#define EDGE 44
typedef struct { int x,y,tile,attr; } spr_t;
struct nv { uint8_t ctrl,pad_top,pad_bot,hud_mode,pf_h,hud_h,backdrop; struct{uint8_t t[ROWS][32],a[ROWS][32],fx,fy;} bg[2];
  uint8_t eon,efx,efy,et[EDGE],ea[EDGE]; int sel,x,y,attr; int n; spr_t q[128]; int cx,cyl,cyh,ct; long writes; } nv, nvl;
uint8_t nv_oam[256], nv_nt[4][1024], nv_chr[8192], nv_pal[32], nv_ctrl, nv_mask, nv_fx; uint32_t nv_v; int nv_frames;
uint32_t nv_fb[344*256]; uint8_t nv_ix[344*256]; uint8_t nv_bgix[344*256];
extern const uint32_t nv_rgb[64];
static void FP_FASTAPASS(2) W(uint32_t A, uint8_t V) {
  nv.writes++;
  switch (A) {
  case 0x4100: nv.ctrl=V; memcpy(nv_zp,RAM,256); if(Page[0x6000>>11]) memcpy(nv_rooms,Page[0x6000>>11]+0x6000,0x800); break; case 0x4105: nv.pad_top=V; break; case 0x4106: nv.pad_bot=V; break;
  case 0x4107: nv.hud_mode=V; break; case 0x4108: nv.pf_h=V; break; case 0x4109: nv.hud_h=V; break; case 0x410A: nv.backdrop=V; break;
  case 0x410E: nv_turbo=V!=0; break;
  case 0x4110: nv.sel=V==2?2:V&1; break; case 0x4111: nv.x=V&31; break;
  case 0x4112: nv.y=V%(nv.sel==2?EDGE:ROWS); break; case 0x4114: if(nv.sel==2) nv.ea[nv.y]=V&3; else nv.bg[nv.sel].a[nv.y][nv.x]=V&3; break;
  case 0x4113: if(nv.sel==2){nv.et[nv.y]=V; break;} nv.bg[nv.sel].t[nv.y][nv.x]=V; if(++nv.x==32){nv.x=0; nv.y=(nv.y+1)%ROWS;} break;
  case 0x4115: if(nv.sel==2){nv.efx=V&7;nv.eon=1;} else nv.bg[nv.sel].fx=V; break;
  case 0x4116: if(nv.sel==2)nv.efy=V&7; else nv.bg[nv.sel].fy=V&7; break;
  case 0x4117: if(V&1)memset(&nv.bg[0],0,sizeof nv.bg[0]); if(V&2)memset(&nv.bg[1],0,sizeof nv.bg[1]); if(V&4)nv.eon=0; break;
  case 0x4120: nv.n=0; break; case 0x4121: nv.cx=V; break; case 0x4122: nv.cyl=V; break; case 0x4123: nv.cyh=V; break; case 0x4124: nv.ct=V; break;
  case 0x4125: if(nv.n<128){spr_t s={nv.cx,(int16_t)(nv.cyh<<8|nv.cyl),nv.ct,V}; nv.q[nv.n++]=s;} break; }
}
void nv_install(void){ memset(&nv,0,sizeof nv); nv_turbo=0; SetWriteHandler(0x4100,0x4125,W); }
void nv_latch(void){ int i; memcpy(nv_oam,SPRAM,256); memcpy(nv_pal,PALRAM,32); for(i=0;i<4;i++)memcpy(nv_nt[i],vnapage[i],1024); for(i=0;i<8;i++)memcpy(nv_chr+i*1024,VPage[i]+i*1024,1024);
  nv_ctrl=PPU[0]; nv_mask=PPU[1]; nv_v=TempAddr; nv_fx=XOffset; nvl=nv; nv_frames++; }
static int px(int tab,int t,int x,int y){ const uint8_t*c=nv_chr+tab+t*16+y; return (c[0]>>(7-x)&1)|((c[8]>>(7-x)&1)<<1); }
static void sprite(int sx,int sy,int t,int a,int y0,int y1){ int tab=(nv_ctrl&8)?0x1000:0,x,y; for(y=0;y<8;y++){int Y=sy+y; if(Y<y0||Y>=y1)continue; for(x=0;x<8;x++){int X=sx+x,p; if(X>255)continue;
   p=px(tab,t,(a&0x40)?7-x:x,(a&0x80)?7-y:y); if(!p)continue; if(nv_ix[Y*256+X]&0x80)continue; { int bg=nv_bgix[Y*256+X]; uint8_t c=nv_pal[16+(a&3)*4+p]&63; nv_ix[Y*256+X]=0x80|((a&0x20)&&(bg&0x40)?(bg&63):c);} }}}
/* bg index buffer: bits 0-5 colour, bit 6 = opaque. ix: final, bit 7 = sprite claimed */
void nv_q(void);
void nv_render(void){ int on=nvl.ctrl&1, pt=on?nvl.pad_top:52, ph=on?nvl.pf_h:240, pb=on?nvl.pad_bot:52, x,y,i; int tab=(nv_ctrl&0x10)?0x1000:0;
  int sx=((nv_v&31)<<3)|nv_fx, sy=((nv_v>>5&31)<<3)|(nv_v>>12&7), nt=nv_v>>10&3; int bgon=nv_mask&8, spon=nv_mask&16; nv_q();
  memset(nv_bgix,0x0F,sizeof nv_bgix);
  if(on||bgon) for(y=0;y<344;y++){ int c; for(x=0;x<256;x++){ int t,a,p,fy; 
      if(y>=pt&&y<pt+ph){ int X=sx+x, Y=y-pt+sy, n=nt; if(!bgon){nv_bgix[y*256+x]=nv_pal[0]&63;continue;} if(X>=256){X-=256;n^=1;} if(Y>=240){Y-=240;n^=2;} t=nv_nt[n][(Y>>3)*32+(X>>3)]; a=nv_nt[n][0x3C0+(Y>>5)*8+(X>>5)]>>(((Y>>2)&4)|((X>>3)&2))&3; p=px(tab,t,X&7,Y&7); }
      else if(on&&(nvl.ctrl&8)&&y<pt+ph+pb){ int b=y>=pt, X=(x+nvl.bg[b].fx)&255; fy=(b?y-pt-ph:y)+nvl.bg[b].fy; t=nvl.bg[b].t[(fy>>3)%ROWS][X>>3]; a=nvl.bg[b].a[(fy>>3)%ROWS][X>>3]; p=px(tab,t,X&7,fy&7); }
      else continue;
      nv_bgix[y*256+x]=p?(nv_pal[a*4+p]&63)|0x40:nv_pal[0]&63; }
    if(on&&nvl.eon&&(nvl.ctrl&8)&&bgon){ int w=8-nvl.efx, s=y+nvl.efy; for(x=0;x<w;x++){ int p=px(tab,nvl.et[s>>3],8-w+x,s&7); nv_bgix[y*256+x]=p?(nv_pal[nvl.ea[s>>3]*4+p]&63)|0x40:nv_pal[0]&63; } }
    (void)c; }
  for(i=0;i<344*256;i++) nv_ix[i]=nv_bgix[i]&63;
  if(spon){ if(on&&(nvl.ctrl&2)) for(i=0;i<nvl.n;i++) sprite(nvl.q[i].x,nvl.q[i].y+pt,nvl.q[i].tile,nvl.q[i].attr,0,344);
    for(i=0;i<64;i++) if(nv_oam[i*4]<0xEF) sprite(nv_oam[i*4+3],nv_oam[i*4]+1+pt,nv_oam[i*4+1],nv_oam[i*4+2],on?0:pt,on?344:pt+ph); }
  for(i=0;i<344*256;i++) nv_ix[i]&=63;
}
int nv_is_on(void){return nvl.ctrl&1;}
int nvl_n; int nvl_q[128][4]; void nv_q(void){ int i; nvl_n=nvl.n; for(i=0;i<nvl.n;i++){nvl_q[i][0]=nvl.q[i].x;nvl_q[i][1]=nvl.q[i].y;nvl_q[i][2]=nvl.q[i].tile;nvl_q[i][3]=nvl.q[i].attr;} }
uint32_t nv_prof[64]; int nv_ph;
int nv_bg_on(void){return nv_mask&8;}
int nv_fast;
int nv_watch; uint8_t nv_seen[0x1000];  /* bit 0 read, bit 1 written, $7000-$7FFF */
