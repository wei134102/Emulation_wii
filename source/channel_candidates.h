#ifndef EW_CHANNEL_CANDIDATES_H
#define EW_CHANNEL_CANDIDATES_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

/* Installed application channels are candidates, not detected forwarders. */
bool channel_candidate(uint64_t title);
size_t channel_filter(uint64_t *titles, size_t count);
void channel_code(uint64_t title, char code[5]);
void channel_hex(uint64_t title, char hex[17]);
bool channel_read(const char *record, size_t len, uint64_t *title);
#endif
