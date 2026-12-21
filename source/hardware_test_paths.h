#ifndef EW_HARDWARE_TEST_PATHS_H
#define EW_HARDWARE_TEST_PATHS_H
/* The isolated SD entry, payload and diagnostics share one HBC directory. */
#if defined(EW_SD_LAYOUT)
#define EW_HW_TEST_DIR "sd:/apps/emulation_wii/"
#elif defined(EW_CHANNEL_SCAN_TEST)
#define EW_HW_TEST_DIR "sd:/apps/emulation_wii_channel_test/"
#else
#define EW_HW_TEST_DIR "sd:/apps/emulation_wii_return_test/"
#endif
#define EW_HW_TEST_PAYLOAD "frontend.dol"
#endif
