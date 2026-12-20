#include "return_policy.h"
#include <assert.h>
int main(void) {
    assert(ew_return_launcher("FC"));
    assert(ew_return_launcher("SFC"));
    assert(ew_return_launcher("GBA"));
    assert(ew_return_launcher("PGM"));
    assert(ew_return_launcher("PSIKYO"));
    assert(!ew_return_launcher("OTHER"));
    assert(!ew_return_launcher(0));
    uint64_t c = UINT64_C(0x0001000145574657);
    assert(ew_return_policy(0,58,1,1)==EW_RETURN_DISABLED);
    assert(ew_return_policy(UINT64_C(0x0000000100000002),58,1,1)==EW_RETURN_DISABLED);
    assert(ew_return_policy(c,58,1,1)==EW_RETURN_READY);
    assert(ew_return_policy(c,58,0,1)==EW_RETURN_UNAVAILABLE);
    assert(ew_return_policy(c,58,1,0)==EW_RETURN_UNAVAILABLE);
    assert(ew_return_policy(c,58,1,5)==EW_RETURN_UNAVAILABLE);
    assert(ew_return_policy(c,249,1,1)==EW_RETURN_UNAVAILABLE);
}
