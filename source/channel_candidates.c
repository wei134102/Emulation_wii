#include "channel_candidates.h"
#include <stdlib.h>

bool channel_candidate(uint64_t title) {
    return (title >> 32) == UINT64_C(0x00010001) && (uint32_t)title != 0;
}
static int compare_id(const void *a, const void *b) {
    const uint64_t x = *(const uint64_t *)a, y = *(const uint64_t *)b;
    return (x > y) - (x < y);
}
size_t channel_filter(uint64_t *titles, size_t count) {
    if (!count) return 0;
    qsort(titles, count, sizeof(*titles), compare_id);
    size_t out = 0;
    for (size_t i = 0; i < count; ++i)
        if (channel_candidate(titles[i]) && (!out || titles[i] != titles[out - 1]))
            titles[out++] = titles[i];
    return out;
}
void channel_code(uint64_t title, char code[5]) {
    for (unsigned i = 0; i < 4; ++i) {
        const unsigned c = (unsigned)(title >> (24 - 8*i)) & 255u;
        code[i] = (c >= 33 && c <= 126) ? (char)c : '.';
    }
    code[4] = 0;
}
void channel_hex(uint64_t title, char hex[17]) {
    static const char digits[] = "0123456789ABCDEF";
    for (unsigned i = 0; i < 16; ++i) hex[i] = digits[(title >> (60 - 4*i)) & 15u];
    hex[16] = 0;
}
bool channel_read(const char *record, size_t len, uint64_t *title) {
    if (len != 17 || record[16] != '\n') return false;
    uint64_t result = 0;
    for (unsigned i = 0; i < 16; ++i) {
        const char c = record[i];
        if (c >= '0' && c <= '9') result = (result << 4) | (unsigned)(c - '0');
        else if (c >= 'A' && c <= 'F') result = (result << 4) | (unsigned)(c - 'A' + 10);
        else return false;
    }
    if (!channel_candidate(result)) return false;
    *title = result;
    return true;
}
