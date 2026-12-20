#include "diag.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

int main(void) {
    Diag d;
    diag_open(&d, "debug.enable", "debug.log");
    diag_write(&d, 7, "FIRST", "off");
    assert(!fopen("debug.log", "rb"));
    FILE *flag = fopen("debug.enable", "wb");
    assert(flag && !fclose(flag));

    diag_open(&d, "debug.enable", "debug.log");
    diag_write(&d, 7, "FIRST", "on");
    diag_open(&d, "debug.enable", "debug.log");
    diag_write(&d, 9, "SECOND", "on");
    FILE *out = fopen("debug.log", "rb");
    assert(out);
    char data[128] = {0};
    assert(fread(data, 1, sizeof(data) - 1, out) > 0 && !fclose(out));
    assert(!strcmp(data, "7 ms  FIRST  on\n9 ms  SECOND  on\n"));

    out = fopen("debug.log", "ab");
    assert(out);
    long remaining = DIAG_LIMIT - 5u - (long)strlen(data);
    while (remaining-- > 0) assert(fputc('x', out) == 'x');
    assert(!fclose(out));
    diag_open(&d, "debug.enable", "debug.log");
    diag_write(&d, 123, "NOT_WRITTEN", "over cap");
    out = fopen("debug.log", "rb");
    assert(out && fseek(out, 0, SEEK_END) == 0);
    assert(ftell(out) == DIAG_LIMIT - 5u && !fclose(out));
}
