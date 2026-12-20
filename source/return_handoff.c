#include "return_policy.h"
#include "chain.h"

#ifdef EW_RETURN_HANDOFF
#include "reload_stub.h"
#include <gccore.h>
#include <string.h>
/* HBC reload-callback layout, matched to the vendored build and config.h.
 * The routine only requests normal IOS launch of an installed title. */
#define EW_STUB_ADDRESS ((void *)0x80001800u)
#define EW_STUB_CONFIG ((volatile uint64_t *)0x80002f00u)
_Static_assert(sizeof(ew_reload_stub) <= 0x1700u, "callback overlaps configuration");

void chain_boot_return(uint64_t target) {
    if (target) {
        EW_STUB_CONFIG[1] = target;
        EW_STUB_CONFIG[0] = UINT64_C(0x4c4f41444b544858);
        DCFlushRange((void *)EW_STUB_CONFIG, 16);
        memcpy(EW_STUB_ADDRESS, ew_reload_stub, sizeof(ew_reload_stub));
        DCFlushRange(EW_STUB_ADDRESS, sizeof(ew_reload_stub));
        ICInvalidateRange(EW_STUB_ADDRESS, sizeof(ew_reload_stub));
    }
    chain_boot();
}
#endif
