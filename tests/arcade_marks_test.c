#include "arcade_marks.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

int main(int argc, char **argv) {
    assert(argc==4);
    const char *primary=argv[1], *temp=argv[2], *backup=argv[3];
    const char *one="pgm/kov.zip", *two="pgm_batch_test/kov.zip";
    ArcadeMarks a={0}, b={0};
    assert(!arcade_marks_load(&a,primary,backup));
    assert(arcade_marks_edit(&a,one,ROM_WII_OK,primary,temp,backup));
    assert(arcade_marks_edit(&a,two,ROM_ISSUE,primary,temp,backup));
    assert(!arcade_marks_edit(&a,"pgm/../invalid.zip",ROM_ISSUE,primary,temp,backup));
    assert(arcade_marks_load(&b,primary,backup));
    assert(arcade_marks_get(&b,one)==ROM_WII_OK && arcade_marks_get(&b,two)==ROM_ISSUE);
    assert(!arcade_marks_edit(&b,two,ROM_UNVERIFIED,primary,"no-such-cn16-dir/mark.tsv",backup));
    assert(arcade_marks_get(&b,two)==ROM_ISSUE);
    FILE *f=fopen(primary,"wb");
    assert(f && fputs("EWARCADE1\n3\tpgm/truncated",f)>=0 && !fclose(f));
    assert(arcade_marks_load(&b,primary,backup));
    assert(arcade_marks_get(&b,one)==ROM_WII_OK && !arcade_marks_get(&b,two));
    assert(arcade_marks_edit(&a,two,ROM_NO_STATUS,primary,temp,backup));
    assert(arcade_marks_load(&b,primary,backup));
    assert(b.count==1 && !arcade_marks_get(&b,two) && arcade_marks_get(&b,one)==ROM_WII_OK);
    arcade_marks_free(&a); arcade_marks_free(&b);
    return 0;
}
