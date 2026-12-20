/* Emulator-independent round-trip fixture; never included in the release. */
#include "chain.h"
#include <fat.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>

int main(int argc, char **argv) {
    if (!fatInitDefault()) return 1;
    const int valid = argc == 3 && !strcmp(argv[1], "sd:/roms/nes") &&
                      !strcmp(argv[2], "ZZ Auto Scan Probe.NES");
    const char *const entry[] = {"sd:/apps/emulation_wii_entry/boot.dol"};
    sleep(2);
    ChainResult result = valid ? chain_prepare(entry, 1) : CHAIN_ARGS;
    FILE *log = fopen("sd:/apps/ew_return_probe/return-probe.log", "wb");
    if (log) {
        fprintf(log, "ROM arguments valid: %d\nSD entry status: %d\n", valid, (int)result);
        fclose(log);
    }
    fatUnmount("sd:");
    if (result != CHAIN_READY) return 2;
    chain_boot();
}
