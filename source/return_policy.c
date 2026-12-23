#include "channel_candidates.h"

#include "return_policy.h"
#include "console_platforms.h"
#include <string.h>

bool ew_return_launcher(const char *system) {
    return system && (!strcmp(system, "FC") || !strcmp(system, "SFC") || !strcmp(system, "GBA") ||
                      !strcmp(system, "PGM") || !strcmp(system, "PSIKYO") || !strcmp(system, "M92") ||
                      !strcmp(system, "FBNEO") || !strcmp(system, "CPS") || !strcmp(system, "NEOGEO") || ew_console_for_system(system));
}

ReturnPolicy ew_return_policy(uint64_t candidate, int ios, int tmd_ok, unsigned ticket_views) {
    if (!channel_candidate(candidate)) return EW_RETURN_DISABLED;
    return ios > 0 && ios < 200 && tmd_ok && ticket_views > 0 && ticket_views <= 4
        ? EW_RETURN_READY : EW_RETURN_UNAVAILABLE;
}
