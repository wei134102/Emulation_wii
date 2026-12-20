#ifndef EW_RETURN_POLICY_H
#define EW_RETURN_POLICY_H
#include <stdint.h>
#include <stdbool.h>
typedef enum {
    EW_RETURN_DISABLED, EW_RETURN_UNAVAILABLE, EW_RETURN_READY
} ReturnPolicy;
bool ew_return_launcher(const char *system);
ReturnPolicy ew_return_policy(uint64_t candidate, int ios, int tmd_ok, unsigned ticket_views);
#endif
