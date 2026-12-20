#ifndef EMU_CHAIN_H
#define EMU_CHAIN_H
#include <stdbool.h>
#include <stdint.h>

typedef enum { CHAIN_READY, CHAIN_MISSING, CHAIN_INVALID, CHAIN_MEMORY, CHAIN_ARGS } ChainResult;
ChainResult chain_prepare(const char *const args[], unsigned count);
void chain_boot(void) __attribute__((noreturn));
#ifdef EW_RETURN_HANDOFF
void chain_boot_return(uint64_t target) __attribute__((noreturn));
#endif

#endif
