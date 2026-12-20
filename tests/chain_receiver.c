#include <fat.h>
#include <gccore.h>
#include <stdio.h>
#include <string.h>
int main(int argc, char **argv) {
    if (fatInitDefault()) {
        FILE *f = fopen("sd:/probe/receiver.txt","wb");
        if (f) {
            const int ok=argc==3 && !strcmp(argv[0],"sd:/probe/receive.dol")
                && !strcmp(argv[1],"sd:/roms/fc folder") && !strcmp(argv[2],"Probe Test.nes");
            fprintf(f,"receiver argc=%d; exact arguments=%s\n",argc,ok?"YES":"NO");
            fclose(f);
        }
        fatUnmount("sd:");
    }
    VIDEO_Init();
    while (1) VIDEO_WaitVSync();
}
