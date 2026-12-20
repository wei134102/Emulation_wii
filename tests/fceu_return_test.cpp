#include "ew_return.h"
#include <cassert>
#include <cstdlib>
#include <cstring>
extern "C" {
#include "chain.h"
}
static ChainResult result = CHAIN_READY;
static unsigned prepares;
extern "C" ChainResult chain_prepare(const char *const args[], unsigned count) {
    assert(count == 1);
    assert(std::strcmp(args[0], "sd:/apps/emulation_wii_input_test/boot.dol") == 0);
    ++prepares;
    return result;
}
extern "C" void chain_boot() { std::abort(); }
int main() {
    char app[] = "sd:/apps/ew_fceugx_return/boot.dol", folder[] = "sd:/roms/nes";
    char rom[] = "demo.nes", marker[] = "--ew-return";
    char target[] = "sd:/apps/emulation_wii_input_test/boot.dol";
    char wrong[] = "sd:/apps/fceugx/boot.dol";
    char *args[] = {app, folder, rom, marker, target};
    EwReturnConfigure(false, 5, args);
    assert(!EwReturnStage() && prepares == 0);
    EwReturnConfigure(true, 3, args);
    assert(!EwReturnStage() && prepares == 0);
    args[4] = wrong;
    EwReturnConfigure(true, 5, args);
    assert(!EwReturnStage() && prepares == 0);
    args[4] = nullptr;
    EwReturnConfigure(true, 5, args);
    assert(!EwReturnStage() && prepares == 0);
    args[4] = target;
    EwReturnConfigure(true, 5, args);
    // Successful launch opt-in outlives the transient FCE autoboot flag.
    assert(EwReturnStage() && prepares == 1);
    result = CHAIN_MISSING;
    assert(!EwReturnStage() && prepares == 2);
    result = CHAIN_INVALID;
    assert(!EwReturnStage() && prepares == 3);
    result = CHAIN_MEMORY;
    assert(!EwReturnStage() && prepares == 4);
}

