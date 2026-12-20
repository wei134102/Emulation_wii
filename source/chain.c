#include "chain.h"
#include "dol_plan.h"

#include <gccore.h>
#include <ogc/system.h>
#include <ogc/irq.h>
#include <stdio.h>
#include <string.h>

#define MAX_DOL (12u * 1024u * 1024u)
typedef struct {
    DolPlan plan;
    struct __argv args;
    char command[1024];
    unsigned char code[512] __attribute__((aligned(32)));
    unsigned char image[] __attribute__((aligned(32)));
} Stage;

static Stage *staged;
extern const unsigned char handoff_begin[], handoff_end[];
_Static_assert(offsetof(DolPlan, sections) == 16 && sizeof(DolSection) == 12, "handoff ABI");
_Static_assert(sizeof(struct __argv) == 24, "HBC argv ABI");

ChainResult chain_prepare(const char *const args[], unsigned count) {
    if (!count || !args[0] || !*args[0]) return CHAIN_ARGS;
    size_t bytes = 1;
    for (unsigned i = 0; i < count; ++i) {
        if (!args[i] || !*args[i]) return CHAIN_ARGS;
        const size_t len = strlen(args[i]) + 1;
        if (len > sizeof(staged->command) - bytes) return CHAIN_ARGS;
        bytes += len;
    }
    FILE *f = fopen(args[0], "rb");
    if (!f) return CHAIN_MISSING;
    long file_size = -1;
    if (!fseek(f, 0, SEEK_END)) file_size = ftell(f);
    if (file_size < 0x100 || (unsigned long)file_size > MAX_DOL || fseek(f, 0, SEEK_SET)) {
        fclose(f);
        return CHAIN_INVALID;
    }
    const size_t stage_size = sizeof(Stage) + (size_t)file_size;
    const uintptr_t hi = (uintptr_t)SYS_GetArena2Hi();
    const uintptr_t lo = (uintptr_t)SYS_GetArena2Lo();
    const size_t code_size = (uintptr_t)handoff_end - (uintptr_t)handoff_begin;
    if (hi <= lo || hi - lo < stage_size + 32 || !code_size || code_size > sizeof(staged->code)) {
        fclose(f);
        return CHAIN_MEMORY;
    }
    Stage *s = (Stage *)((hi - stage_size) & ~(uintptr_t)31);
    SYS_SetArena2Hi(s);
    const bool read_ok = fread(s->image, 1, file_size, f) == (size_t)file_size;
    fclose(f);
    if (!read_ok || !dol_plan(&s->plan,s->image,file_size)) {
        SYS_SetArena2Hi((void *)hi);
        return CHAIN_INVALID;
    }
    char *out = s->command;
    for (unsigned i = 0; i < count; ++i) {
        const size_t len = strlen(args[i]) + 1;
        memcpy(out, args[i], len);
        out += len;
    }
    *out = 0;
    s->args = (struct __argv){.argvMagic = ARGV_MAGIC, .commandLine = s->command, .length = (int)bytes};
    memcpy(s->code,handoff_begin,code_size);
    DCFlushRange(s,stage_size);
    ICInvalidateRange(s->code,code_size);
    staged = s;
    return CHAIN_READY;
}

void chain_boot(void) {
    typedef void (*Handoff)(const DolPlan *, const void *, const struct __argv *);
    Stage *s = staged;
    SYS_ResetSystem(SYS_SHUTDOWN,0,0);
    IRQ_Disable();
    ((Handoff)(void *)s->code)(&s->plan,s->image,&s->args);
    __builtin_unreachable();
}
