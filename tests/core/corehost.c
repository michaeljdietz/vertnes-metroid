/* corehost.c - runs a core through the real libretro calls: corehost CORE ROM FRAMES flip(0/1) [picture.ppm frame], SEED=n picks other buttons
 * Scripted buttons, prints running hashes of picture and sound every 1000 frames. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <stdbool.h>
#include <dlfcn.h>
#include <time.h>
#include "libretro.h"
static uint8_t btn[16], rom[1<<20]; static uint32_t fb[256*344]; static unsigned W,H; static int fmt=-1; static const char*opt;
static uint64_t hv=1469598103934665603ull, ha=1469598103934665603ull; static long nsamp; static int nplain;
static void mix(uint64_t*h,const void*p,size_t n){const uint8_t*b=p;while(n--){*h^=*b++;*h*=1099511628211ull;}}
static bool env(unsigned c,void*d){
 if(c==RETRO_ENVIRONMENT_SET_PIXEL_FORMAT){fmt=*(int*)d;return true;}
 if(c==RETRO_ENVIRONMENT_GET_VARIABLE){struct retro_variable*v=d; v->value=!strcmp(v->key,"nesvert_view_flip")?opt:NULL; return v->value!=NULL;}
 if(c==RETRO_ENVIRONMENT_SET_VARIABLES)return true; return false;}
static void vid(const void*d,unsigned w,unsigned h,size_t p){W=w;H=h;for(unsigned y=0;y<h&&y<344;y++){memcpy(fb+y*256,(const char*)d+y*p,w*4);mix(&hv,fb+y*256,w*4);}}
static size_t aud(const int16_t*d,size_t f){mix(&ha,d,f*4);nsamp+=f;return f;}
static void aud1(int16_t l,int16_t r){int16_t x[2]={l,r};aud(x,1);}
static void poll_(void){}
static int16_t inp(unsigned p,unsigned d,unsigned i,unsigned id){(void)d;(void)i;return p==0&&id<16?btn[id]:0;}
int main(int c,char**v){
 void*l=dlopen(v[1],RTLD_NOW);if(!l){puts(dlerror());return 1;}
#define F(n) __typeof__(n)*p_##n=(__typeof__(n)*)dlsym(l,#n)
 F(retro_set_environment);F(retro_set_video_refresh);F(retro_set_audio_sample);F(retro_set_audio_sample_batch);F(retro_set_input_poll);F(retro_set_input_state);F(retro_init);F(retro_load_game);F(retro_run);F(retro_get_system_info);F(retro_get_system_av_info);F(retro_unload_game);F(retro_deinit);
 opt=atoi(v[4])?"enabled":"disabled";
 struct retro_system_info si;memset(&si,0,sizeof si);p_retro_get_system_info(&si);
 p_retro_set_environment(env);p_retro_set_video_refresh(vid);p_retro_set_audio_sample(aud1);p_retro_set_audio_sample_batch(aud);p_retro_set_input_poll(poll_);p_retro_set_input_state(inp);p_retro_init();
 FILE*f=fopen(v[2],"rb");struct retro_game_info g={v[2],rom,fread(rom,1,sizeof rom,f),NULL};fclose(f);
 if(!p_retro_load_game(&g)){puts("LOAD FAILED");return 1;}
 struct retro_system_av_info av;p_retro_get_system_av_info(&av);
 fprintf(stderr,"%s %s %ux%u %.4f Hz fmt %d\n",si.library_name,si.library_version,av.geometry.base_width,av.geometry.base_height,av.timing.fps,fmt);
 int n=atoi(v[3]),dump=c>6?atoi(v[6]):-1;uint32_t r=getenv("SEED")?atoi(getenv("SEED")):12345;clock_t t=clock();
 for(int i=0;i<n;i++){memset(btn,0,16);
  if(i==100||i==160||i==220)btn[3]=1;               /* START through title and menu */
  else if(i>700){ if(i%40==0)r=r*1103515245u+12345u; unsigned k=r>>16;
   if((i/1200)%2) btn[6]=1; else btn[7]=1;           /* left, right */
   if(k&3)btn[8]=(i%40)<25; if(k&4)btn[0]=(i>>2)&1; if((k&0x70)==0){btn[4]=1;btn[2]=(i%40)<3;} if((k&0x700)==0){btn[5]=1;btn[6]=btn[7]=0;} }
  if(getenv("CHORD")&&i>300){memset(btn,0,16);btn[2]=btn[4]=(i%20)<4;}
  p_retro_run();
  if(getenv("CHORD")&&i>300){int plain=1;for(int y=0;y<52;y++)for(int x=0;x<256;x++)if((fb[y*256+x]^fb[0])&0xffffff)plain=0;if(plain)nplain++;if(i==n-1)printf("original-view pictures: %d\n",nplain);}
  if(i==dump){FILE*o=fopen(v[5],"wb");fprintf(o,"P6 %u %u 255\n",W,H);for(unsigned k=0;k<W*H;k++){putc(fb[k]>>16,o);putc(fb[k]>>8,o);putc(fb[k],o);}fclose(o);}
  if((i+1)%1000==0)printf("%d %ux%u video %016llx sound %016llx samples %ld\n",i+1,W,H,(unsigned long long)hv,(unsigned long long)ha,nsamp);}
 fprintf(stderr,"%.0f fps\n",n/((double)(clock()-t)/CLOCKS_PER_SEC));
 p_retro_unload_game();p_retro_deinit();return 0;}
