#include <fat.h>
#include <gccore.h>
#include <malloc.h>
#include <stdbool.h>
#include <stdio.h>
#include <wiiuse/wpad.h>
#include "chain.h"

static const char *const paths[] = {
    "sd:/apps/emulation_wii/cores/fbneo_cps12/boot.dol",
    "sd:/apps/emulation_wii/cores/fbneo_neogeo/boot.dol"
};

int main(void) {
    VIDEO_Init();
    PAD_Init();
    WPAD_Init();
    GXRModeObj *mode=VIDEO_GetPreferredMode(NULL);
    void *frame=MEM_K0_TO_K1(SYS_AllocateFramebuffer(mode));
    console_init(frame,20,20,mode->fbWidth,mode->xfbHeight,mode->fbWidth*VI_DISPLAY_PIX_SZ);
    VIDEO_Configure(mode);
    VIDEO_SetNextFramebuffer(frame);
    VIDEO_SetBlack(false);
    VIDEO_Flush();
    VIDEO_WaitVSync();
    if(mode->viTVMode & VI_NON_INTERLACE) VIDEO_WaitVSync();
    if(!fatInitDefault()) { printf("SD mount failed\n"); return 1; }
    unsigned selected=0;
    bool redraw=true;
    for(;;) {
        if(redraw) {
            printf("\x1b[2J\x1b[HEmulation Wii - Arcade Test\n\n%s CPS-1 / CPS-2\n%s Neo Geo (MVS)\n\nUp / Down: select   A: start   B: leave\n",selected==0?">":" ",selected==1?">":" ");
            redraw=false;
        }
        PAD_ScanPads(); WPAD_ScanPads();
        const u32 p=PAD_ButtonsDown(0), w=WPAD_ButtonsDown(0);
        if(p & PAD_BUTTON_B || w & (WPAD_BUTTON_B|WPAD_BUTTON_HOME|WPAD_CLASSIC_BUTTON_B)) break;
        if(p & (PAD_BUTTON_UP|PAD_BUTTON_DOWN) ||
           w & (WPAD_BUTTON_UP|WPAD_BUTTON_DOWN|WPAD_CLASSIC_BUTTON_UP|WPAD_CLASSIC_BUTTON_DOWN)) {
            selected^=1; redraw=true;
        }
        if(p & PAD_BUTTON_A || w & (WPAD_BUTTON_A|WPAD_CLASSIC_BUTTON_A)) {
            const char *args[]={paths[selected]};
            const ChainResult res=chain_prepare(args,1);
            if(res==CHAIN_READY) { WPAD_Shutdown(); fatUnmount("sd:"); chain_boot(); }
            printf("\nCannot load core (%d).\n",(int)res);
        }
        VIDEO_WaitVSync();
    }
    WPAD_Shutdown(); fatUnmount("sd:");
    return 0;
}

