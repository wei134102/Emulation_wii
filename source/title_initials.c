#include "title_initials.h"
#include "han_initials.h"
#include <stdint.h>

size_t title_initials(const char *title, char *output, size_t cap) {
    if (!cap) return 0;
    const unsigned char *p = (const unsigned char *)title;
    size_t n = 0;
    while (*p && n + 1 < cap) {
        uint32_t ch = *p++;
        unsigned remaining = 0;
        uint32_t minimum = 0;
        if (ch >= 0xc2 && ch <= 0xdf) { ch &= 0x1f; remaining = 1; minimum = 0x80; }
        else if (ch >= 0xe0 && ch <= 0xef) { ch &= 0x0f; remaining = 2; minimum = 0x800; }
        else if (ch >= 0xf0 && ch <= 0xf4) { ch &= 7; remaining = 3; minimum = 0x10000; }
        else if (ch >= 0x80) continue;
        while (remaining && (*p & 0xc0) == 0x80) {
            ch = (ch << 6) | (*p++ & 0x3f);
            --remaining;
        }
        if (remaining || ch < minimum || ch > 0x10ffff || (ch >= 0xd800 && ch <= 0xdfff)) continue;
        if (ch >= 0xff10 && ch <= 0xff19) ch -= 0xfee0;
        if ((ch >= 0xff21 && ch <= 0xff3a) || (ch >= 0xff41 && ch <= 0xff5a)) ch -= 0xfee0;
        if (ch >= 'A' && ch <= 'Z') ch += 'a' - 'A';
        if ((ch >= 'a' && ch <= 'z') || (ch >= '0' && ch <= '9')) output[n++] = (char)ch;
        else if (ch >= 0x3400 && ch < 0x3400 + sizeof(han_initials) && han_initials[ch-0x3400])
            output[n++] = (char)han_initials[ch-0x3400];
    }
    output[n] = 0;
    return n;
}
