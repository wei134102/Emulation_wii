#include "diag.h"

#include <errno.h>
#include <stdio.h>

void diag_open(Diag *d, const char *flag, const char *log) {
    *d = (Diag){0};
    FILE *f = fopen(flag, "rb");
    if (!f) return;
    fclose(f);

    long size = 0;
    f = fopen(log, "rb");
    if (f) {
        size = fseek(f, 0, SEEK_END) == 0 ? ftell(f) : -1;
        fclose(f);
    } else if (errno != ENOENT) return;

    if (size < 0 || (unsigned long)size >= DIAG_LIMIT) return;
    *d = (Diag){log, DIAG_LIMIT - (size_t)size};
}

void diag_write(Diag *d, unsigned elapsed, const char *event, const char *detail) {
    if (!d->path) return;
    char line[192];
    const int size = snprintf(line, sizeof(line), "%u ms  %s  %s\n", elapsed, event, detail);
    if (size <= 0 || (size_t)size >= sizeof(line)) return;
    if ((size_t)size > d->remaining) {
        d->path = NULL;
        return;
    }
    // Commit each checkpoint independently so a later freeze preserves the last one.
    FILE *f = fopen(d->path, "ab");
    if (!f) {
        d->path = NULL;
        return;
    }
    const size_t done = fwrite(line, 1, (size_t)size, f);
    const int status = fclose(f);
    if (done != (size_t)size || status) d->path = NULL;
    else d->remaining -= done;
}
