/* A regular SD homebrew launcher. It does not install or alter a Wii channel. */
#include "chain.h"
#include <fat.h>
#include <stdio.h>

#ifdef EW_HARDWARE_RETURN_TEST
#include "hardware_test_paths.h"
#define FRONTEND_DOL EW_HW_TEST_DIR EW_HW_TEST_PAYLOAD
#define ENTRY_LOG EW_HW_TEST_DIR "entry.log"
#else
#define FRONTEND_DOL "sd:/apps/emulation_wii_input_test/boot.dol"
#define ENTRY_LOG "sd:/apps/emulation_wii_entry/entry.log"
#endif

int main(void) {
    if (!fatInitDefault()) return 1;
    const char *const args[] = {FRONTEND_DOL, "--ew-via-entry"};
    const ChainResult result = chain_prepare(args, 2);
    FILE *note = fopen(ENTRY_LOG, "wb");
    if (note) {
        fprintf(note, "SD entry: target status %d\n", (int)result);
        fclose(note);
    }
    fatUnmount("sd:");
    if (result != CHAIN_READY) return 2;
    chain_boot();
}
