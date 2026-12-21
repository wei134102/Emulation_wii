#include "text_fit.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

typedef struct { unsigned calls, glyphs; } Work;
static unsigned width(const wchar_t *text, void *context) {
    Work *w = context;
    ++w->calls;
    unsigned sum = 0;
    for (; *text; ++text) {
        ++w->glyphs;
        sum += *text > 127 ? 20u : 10u;
    }
    return sum;
}
static void old_fit(wchar_t *text, unsigned max, Work *w) {
    size_t n = wcslen(text);
    if (n > 1 && width(text,w) > max) {
        do { text[--n] = 0; text[n-1] = 0x2026; }
        while (n > 1 && width(text,w) > max);
    }
}
int main(void) {
    const wchar_t *sample = L"Knights of Valour Super Heroes, V303CN, Nov 21 2008 19:03:49, set 2 extended long description";
    for (unsigned m = 21; m <= 1010; ++m) {
        wchar_t old[256], fast[256];
        wcscpy(old,sample); wcscpy(fast,sample);
        Work lhs={0}, rhs={0};
        old_fit(old,m,&lhs);
        unsigned natural=ew_fit_title(fast,m,width,&rhs);
        assert(natural==wcslen(sample)*10);
        assert(!wcscmp(old,fast));
        assert(rhs.calls<=9);
    }
    wchar_t original[] = {0x4e09, 0x56fd, 0x6218, 0x7eaa, 0};
    wchar_t unicode[5]; wcscpy(unicode,original);
    Work w={0};
    assert(ew_fit_title(unicode,61,width,&w)==80 && wcslen(unicode)==3 && unicode[2]==0x2026);
    wcscpy(unicode,original);
    assert(ew_fit_title(unicode,12,width,&w)==80 && !*unicode);
    wchar_t a[256], b[256]; wcscpy(a,sample); wcscpy(b,sample);
    Work before={0}, after={0}; old_fit(a,185,&before);
    ew_fit_title(b,185,width,&after);
    printf("185px: widths %u -> %u, glyph visits %u -> %u (first fit, cold cache)\n",
           before.calls,after.calls,before.glyphs,after.glyphs);
    return 0;
}
