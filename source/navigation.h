#ifndef EMU_NAVIGATION_H
#define EMU_NAVIGATION_H

#include <stddef.h>
#include <stdint.h>

enum {
    KEY_UP = 1u << 0, KEY_DOWN = 1u << 1, KEY_LEFT = 1u << 2, KEY_RIGHT = 1u << 3,
    KEY_PLUS = 1u << 4, KEY_MINUS = 1u << 5, KEY_A = 1u << 6, KEY_B = 1u << 7,
    KEY_CLEAR = 1u << 8, KEY_DELETE = 1u << 9, KEY_HOME = 1u << 10,
    KEY_COUNT = 11
};
#define NAV_RELEASE_MS 20u

typedef struct {
    uint32_t locked, releasing;
    uint32_t release_since[KEY_COUNT];
} NavInput;

int nav_axis(int position, int min, int center, int max);
uint32_t nav_stick(uint32_t previous, int x, int y);
uint32_t nav_press(NavInput *state, uint32_t held, uint32_t now);
int nav_direction(uint32_t keys, uint32_t positive, uint32_t negative);
void nav_list(size_t *selected, size_t *top, size_t count, size_t rows, uint32_t keys);
size_t nav_platform(size_t tab, size_t count, uint32_t keys);

#endif
