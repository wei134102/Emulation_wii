#include "channel_candidates.h"
#include <assert.h>
#include <string.h>
int main(void) {
    uint64_t titles[] = {
        UINT64_C(0x0001000145574657), UINT64_C(0x0000000100000002),
        UINT64_C(0x0001000141424344), UINT64_C(0x0001000145574657),
        UINT64_C(0x0001000000004546), UINT64_C(0x0001000200004841),
        UINT64_C(0x0001000100000000)
    };
    assert(channel_filter(NULL,0)==0);
    assert(channel_filter(titles,sizeof(titles)/sizeof(titles[0]))==2);
    assert(titles[0]==UINT64_C(0x0001000141424344));
    assert(titles[1]==UINT64_C(0x0001000145574657));
    char code[5], hex[17], record[]="0001000145574657\n";
    channel_code(titles[1],code);
    assert(!strcmp(code,"EWFW"));
    channel_code(UINT64_C(0x0001000101ff5533),code);
    assert(!strcmp(code,"..U3"));
    channel_hex(titles[1],hex);
    assert(!strcmp(hex,"0001000145574657"));
    uint64_t value=0;
    assert(channel_read(record,sizeof(record)-1,&value)&&value==titles[1]);
    assert(!channel_read(record,sizeof(record)-2,&value)&&value==titles[1]);
    assert(!channel_read("0001000245574657\n",17,&value));
    assert(!channel_read("000100014557465g\n",17,&value));
}
