#include "chain.h"
#include <fat.h>
#include <stdio.h>
int main(void) {
    if (!fatInitDefault()) return 1;
    const char *args[] = {"sd:/probe/receive.dol","sd:/roms/fc folder","Probe Test.nes"};
    const ChainResult result = chain_prepare(args,3);
    FILE *f=fopen("sd:/probe/sender.txt","wb");
    if (f) { fprintf(f, "sender result %d\n",result); fclose(f); }
    if (result != CHAIN_READY) return 2;

    chain_boot();
}
