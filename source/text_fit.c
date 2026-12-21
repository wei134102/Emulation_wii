#include "text_fit.h"

unsigned ew_fit_title(wchar_t *text, unsigned limit, EWTextWidth width, void *context) {
    const size_t len = wcslen(text);
    const unsigned original = width(text, context);
    if (len <= 1 || original <= limit) return original;
    wchar_t ellipsis[] = {0x2026, 0};
    if (width(ellipsis, context) > limit) {
        *text = 0;
        return original;
    }
    // Search whole code points. A fitting prefix grows by its glyph advances.
    size_t low = 0, high = len - 2;
    while (low < high) {
        const size_t mid = low + (high - low + 1) / 2;
        const wchar_t at = text[mid], next = text[mid + 1];
        text[mid] = ellipsis[0];
        text[mid + 1] = 0;
        const unsigned measured = width(text, context);
        text[mid] = at;
        text[mid + 1] = next;
        if (measured <= limit) low = mid;
        else high = mid - 1;
    }
    text[low] = ellipsis[0];
    text[low + 1] = 0;
    return original;
}
