#ifndef EW_M92_RETURN_ARG_H
#define EW_M92_RETURN_ARG_H
#include <stdint.h>
#include <string.h>

#define EW_M92_RETURN_PREFIX "EWRETURN="
/* A regular installed Wii channel; never a system title or a path. */
static inline uint64_t ew_m92_return_arg(const char *arg)
{
    uint64_t id = 0;
    unsigned i;
    if (!arg || strlen(arg) != sizeof(EW_M92_RETURN_PREFIX) - 1 + 16 ||
        strncmp(arg, EW_M92_RETURN_PREFIX, sizeof(EW_M92_RETURN_PREFIX) - 1))
        return 0;
    arg += sizeof(EW_M92_RETURN_PREFIX) - 1;
    for (i = 0; i < 16; ++i) {
        const char c = arg[i];
        if (c >= '0' && c <= '9') id = (id << 4) | (unsigned)(c - '0');
        else if (c >= 'A' && c <= 'F') id = (id << 4) | (unsigned)(c - 'A' + 10);
        else return 0;
    }
    return (id >> 32) == UINT64_C(0x00010001) && (uint32_t)id ? id : 0;
}
#endif

