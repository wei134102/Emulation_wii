#include "navigation.h"

uint32_t nav_press(NavInput *s, uint32_t held, uint32_t now) {
    uint32_t pressed = 0;
    for (unsigned i = 0; i < KEY_COUNT; ++i) {
        const uint32_t bit = 1u << i;
        // A short gap in one controller's report must not re-arm the same action.
        if ((s->releasing & bit) && now - s->release_since[i] >= NAV_RELEASE_MS) {
            s->locked &= ~bit;
            s->releasing &= ~bit;
        }
        if (held & bit) {
            if (!(s->locked & bit)) pressed |= bit;
            s->locked |= bit;
            s->releasing &= ~bit;
        } else if ((s->locked & bit) && !(s->releasing & bit)) {
            s->releasing |= bit;
            s->release_since[i] = now;
        }
    }
    const uint32_t pairs[] = {KEY_UP | KEY_DOWN, KEY_LEFT | KEY_RIGHT, KEY_PLUS | KEY_MINUS};
    for (unsigned i = 0; i < sizeof(pairs) / sizeof(*pairs); ++i)
        if ((held & pairs[i]) == pairs[i]) pressed &= ~pairs[i];
    return pressed;
}

int nav_direction(uint32_t keys, uint32_t positive, uint32_t negative) {
    return !!(keys & positive) - !!(keys & negative);
}

void nav_list(size_t *selected, size_t *top, size_t count, size_t rows, uint32_t keys) {
    if (!count || !rows) {
        *selected = *top = 0;
        return;
    }
    int direction = nav_direction(keys, KEY_DOWN, KEY_UP);
    size_t step = 1;
    if (!direction) {
        direction = nav_direction(keys, KEY_RIGHT, KEY_LEFT);
        step = rows;
    }
    if (direction < 0) *selected -= *selected < step ? *selected : step;
    if (direction > 0) {
        const size_t room = count - 1 - *selected;
        *selected += room < step ? room : step;
    }
    if (*selected < *top) *top = *selected;
    if (*selected - *top >= rows) *top = *selected - rows + 1;
}

size_t nav_platform(size_t tab, size_t count, uint32_t keys) {
    if (!count) return 0;
    int direction = nav_direction(keys, KEY_PLUS, KEY_MINUS);
    if (direction > 0) return (tab + 1) % count;
    if (direction < 0) return tab ? tab - 1 : count - 1;
    return tab;
}

// Invalid/uninitialized calibration is neutral. Scale calibrated axes to -100..100.
int nav_axis(int position, int min, int center, int max) {
    if (center - min < 4 || max - center < 4) return 0;
    if (position <= min) return -100;
    if (position >= max) return 100;
    return (position - center) * 100 / (position < center ? center - min : max - center);
}

uint32_t nav_stick(uint32_t previous, int x, int y) {
    const int ax = x < 0 ? -x : x, ay = y < 0 ? -y : y;
    const uint32_t h = x < 0 ? KEY_LEFT : KEY_RIGHT;
    const uint32_t v = y < 0 ? KEY_DOWN : KEY_UP;
    // A latched direction needs a smaller release threshold. Never emit diagonals.
    if ((previous & h) && ax >= 28 && ay < ax + 12) return h;
    if ((previous & v) && ay >= 28 && ax < ay + 12) return v;
    if (ax >= ay && ax >= 45) return h;
    if (ay > ax && ay >= 45) return v;
    return 0;
}
