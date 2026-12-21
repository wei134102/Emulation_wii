#ifndef EW_TEXT_FIT_H
#define EW_TEXT_FIT_H
#include <wchar.h>
typedef unsigned (*EWTextWidth)(const wchar_t *text, void *context);
/* Shorten to a bounded prefix plus ellipsis; return the original measured width. */
unsigned ew_fit_title(wchar_t *text, unsigned limit, EWTextWidth width, void *context);
#endif
