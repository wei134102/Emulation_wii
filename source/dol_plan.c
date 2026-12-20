#include "dol_plan.h"

static uint32_t be32(const unsigned char *p) {
    return (uint32_t)p[0] << 24 | (uint32_t)p[1] << 16 | (uint32_t)p[2] << 8 | p[3];
}

static bool mem1(uint32_t start, uint32_t length) {
    // The first supported emulator is an ordinary MEM1 homebrew DOL.
    // Keep low Wii system memory/reload stub and the MEM2 staging block untouched.
    return start >= 0x80003100u && start < 0x81800000u && length <= 0x81800000u - start;
}

bool dol_plan(DolPlan *p, const unsigned char *file, size_t size) {
    if (size < 0x100) return false;
    *p = (DolPlan){0};
    p->entry = be32(file + 0xe0);
    p->bss = be32(file + 0xd8);
    p->bss_size = be32(file + 0xdc);
    if ((p->entry & 3) || !mem1(p->entry, 32) ||
        (p->bss_size && !mem1(p->bss,p->bss_size))) return false;
    bool args_slot = false;
    for (unsigned i = 0; i < 18; ++i) {
        const uint32_t off = be32(file + i * 4);
        const uint32_t addr = be32(file + 0x48 + i * 4);
        const uint32_t len = be32(file + 0x90 + i * 4);
        if (!len) continue;
        if (off < 0x100 || off > size || len > size - off || !mem1(addr,len)) return false;
        for (uint32_t j = 0; j < p->count; ++j) {
            const DolSection *prev = &p->sections[j];
            if (addr < prev->dest + prev->size && prev->dest < addr + len) return false;
        }
        if (i < 7 && p->entry >= addr && len >= 32 && p->entry - addr <= len - 32) {
            args_slot = be32(file + off + p->entry - addr + 4) == 0x5f617267u;
        }
        p->sections[p->count++] = (DolSection){off, addr, len};
    }
    return args_slot;
}
