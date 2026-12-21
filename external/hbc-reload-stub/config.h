/* Reload-stub settings extracted from the upstream HBC config.h. */
#define USBGECKO_CHANNEL 1
#define STUB_MAGIC 0x4c4f41444b544858ull
#define STUB_ADDR_MAGIC ((u64 *) 0x80002f00)
#define STUB_ADDR_TITLE ((u64 *) 0x80002f08)
#define UNCHANGED IOS_GetVersion()
#define MY_TITLEID 0x000100014f484243ull
#define STUB_LOAD_IOS_VERSION UNCHANGED
