#ifndef EMU_DIAG_H
#define EMU_DIAG_H

#include <stddef.h>

#define DIAG_LIMIT (64u * 1024u)
typedef struct {
    const char *path;
    size_t remaining;
} Diag;

void diag_open(Diag *diag, const char *flag, const char *log);
void diag_write(Diag *diag, unsigned elapsed_ms, const char *event, const char *detail);

#endif
