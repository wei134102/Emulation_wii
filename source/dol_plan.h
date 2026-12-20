#ifndef EMU_DOL_PLAN_H
#define EMU_DOL_PLAN_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

typedef struct { uint32_t offset, dest, size; } DolSection;
typedef struct {
    uint32_t entry, bss, bss_size, count;
    DolSection sections[18];
} DolPlan;

bool dol_plan(DolPlan *plan, const unsigned char *file, size_t size);
#endif
