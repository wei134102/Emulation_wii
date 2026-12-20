#include "navigation.h"

#include <assert.h>
#include <stdio.h>

int main(void) {
    NavInput input = {0};
    size_t sel = 0, top = 0;
    assert(nav_press(&input, KEY_DOWN, 0) == KEY_DOWN);
    assert(nav_press(&input, KEY_DOWN, 50) == 0);            // still held
    assert(nav_press(&input, 0, 100) == 0);
    assert(nav_press(&input, KEY_DOWN, 116) == 0);           // one scan gap is not a new press
    assert(nav_press(&input, 0, 134) == 0);
    assert(nav_press(&input, KEY_DOWN, 168) == KEY_DOWN);    // deliberate second tap
    assert(nav_press(&input, KEY_DOWN | KEY_MINUS, 185) == KEY_MINUS);
    assert(nav_press(&input, KEY_MINUS | KEY_PLUS, 202) == 0);
    assert(nav_press(&input, 0, 222) == 0);
    assert(nav_press(&input, KEY_PLUS, 255) == KEY_PLUS);

    input = (NavInput){0};
    assert(nav_press(&input, KEY_UP | KEY_DOWN, 0) == 0);
    assert(nav_press(&input, KEY_DOWN, 17) == 0);
    assert(nav_press(&input, 0, 34) == 0);
    assert(nav_press(&input, KEY_UP, 67) == KEY_UP);
    input = (NavInput){0};
    assert(nav_press(&input, KEY_PLUS, UINT32_MAX - 30u) == KEY_PLUS);
    assert(nav_press(&input, 0, UINT32_MAX - 12u) == 0);
    assert(nav_press(&input, KEY_PLUS, 10) == KEY_PLUS);    // millisecond counter overflow
    assert(nav_press(&input, KEY_PLUS, 9999) == 0);

    nav_list(&sel, &top, 14, 6, KEY_UP);
    assert(sel == 0 && top == 0);
    for (size_t i = 1; i < 14; ++i) {
        nav_list(&sel, &top, 14, 6, KEY_DOWN);
        assert(sel == i);
        assert(top == (i >= 6 ? i - 5 : 0));
    }
    nav_list(&sel, &top, 14, 6, KEY_DOWN);
    assert(sel == 13 && top == 8);
    for (size_t i = 13; i > 0; --i) {
        nav_list(&sel, &top, 14, 6, KEY_UP);
        assert(sel == i - 1 && top <= sel && sel - top < 6);
    }
    nav_list(&sel, &top, 14, 6, KEY_RIGHT);
    assert(sel == 6 && top == 1);
    nav_list(&sel, &top, 14, 6, KEY_LEFT);
    assert(sel == 0 && top == 0);
    nav_list(&sel, &top, 1, 6, KEY_RIGHT);
    assert(sel == 0 && top == 0);
    nav_list(&sel, &top, 0, 6, KEY_UP);
    assert(sel == 0 && top == 0);

    size_t tab = 0;
    for (size_t i = 0; i < 4; ++i) {
        tab = nav_platform(tab, 4, KEY_PLUS);
        assert(tab == (i + 1) % 4);
    }
    for (size_t i = 0; i < 4; ++i) {
        tab = nav_platform(tab, 4, KEY_MINUS);
        assert(tab == 3 - i);
    }
    assert(nav_platform(2, 4, KEY_PLUS | KEY_MINUS) == 2);
    assert(nav_axis(99, 0, 0, 255) == 0);
    assert(nav_axis(32, 0, 32, 63) == 0);
    assert(nav_axis(0, 0, 32, 63) == -100);
    assert(nav_axis(63, 0, 32, 63) == 100);
    assert(nav_stick(0, 0, 44) == 0);
    assert(nav_stick(0, 0, 45) == KEY_UP);
    assert(nav_stick(KEY_UP, 0, 30) == KEY_UP);
    assert(nav_stick(KEY_UP, 0, 27) == 0);
    assert(nav_stick(0, 0, -90) == KEY_DOWN);
    assert(nav_stick(KEY_UP, 51, 47) == KEY_UP);
    assert(nav_stick(KEY_UP, 74, 47) == KEY_RIGHT);
    assert(nav_stick(KEY_RIGHT, -74, 47) == KEY_LEFT);
    puts("Native navigation: hold/release, duplicates, opposing keys, 14-row scroll, page and platform checks passed.");
}
