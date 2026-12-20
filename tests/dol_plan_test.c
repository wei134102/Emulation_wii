#include "dol_plan.h"
#include <assert.h>
#include <stdio.h>

static void put32(unsigned char *p, uint32_t x) {
    for (int i=3;i>=0;--i) {
        p[i]=(unsigned char)x;
        x>>=8;
    }
}

int main(void) {
    unsigned char data[0x140]={0};
    DolPlan plan;
    put32(data+0,0x100);
    put32(data+0x48,0x80003f00);
    put32(data+0x90,0x40);
    put32(data+0xe0,0x80003f00);
    put32(data+0x104,0x5f617267);
    assert(dol_plan(&plan,data,sizeof(data)));
    assert(plan.entry==0x80003f00 && plan.count==1 && plan.sections[0].size==0x40);
    assert(!dol_plan(&plan,data,sizeof(data)-1));
    put32(data+0x48,0x80001800);
    assert(!dol_plan(&plan,data,sizeof(data)));
    put32(data+0x48,0x80003f00);
    put32(data+0x104,0);
    assert(!dol_plan(&plan,data,sizeof(data)));
    put32(data+0x104,0x5f617267);
    put32(data+0xdc,0xffffffff);
    assert(!dol_plan(&plan,data,sizeof(data)));
    put32(data+0xdc,0);
    put32(data+4,0x110);
    put32(data+0x4c,0x80003f10);
    put32(data+0x94,0x10);
    assert(!dol_plan(&plan,data,sizeof(data)));
    puts("DOL validation: valid, truncation, protected addresses, unsafe BSS, magic, and overlap checked.");
}
