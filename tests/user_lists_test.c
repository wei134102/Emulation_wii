#include "user_lists.h"

#include <assert.h>
#include <stdio.h>
#include <string.h>

static void write_text(const char *file, const char *text) {
    FILE *f = fopen(file, "wb");
    assert(f);
    fputs(text, f);
    fclose(f);
}

int main(int argc, char **argv) {
    assert(argc == 4);
    const char *file = argv[1], *temp = argv[2], *backup = argv[3];
    UserList list;
    user_list_init(&list, 3);
    assert(!user_list_load(&list, file, backup) && !list.count);

    assert(user_list_toggle(&list, "nes/a.nes", file, temp, backup));
    assert(user_list_toggle(&list, "snes/b.sfc", file, temp, backup));
    assert(list.count == 2 && !strcmp(list.paths[0], "snes/b.sfc"));
    assert(user_list_has(&list, "nes/a.nes"));

    /* Touch moves to front without duplicating. */
    assert(user_list_touch(&list, "nes/a.nes", file, temp, backup));
    assert(list.count == 2 && !strcmp(list.paths[0], "nes/a.nes") && user_list_rank(&list, "snes/b.sfc") == 1);

    /* Toggle removes an existing entry. */
    assert(user_list_toggle(&list, "snes/b.sfc", file, temp, backup));
    assert(list.count == 1 && !user_list_has(&list, "snes/b.sfc"));

    /* Limit drops the oldest. */
    assert(user_list_touch(&list, "gba/c.gba", file, temp, backup));
    assert(user_list_touch(&list, "pgm/d.zip", file, temp, backup));
    assert(user_list_touch(&list, "pgm/e.zip", file, temp, backup));
    assert(list.count == 3 && !user_list_has(&list, "nes/a.nes") && !strcmp(list.paths[0], "pgm/e.zip"));

    /* Unsafe paths are rejected and nothing changes. */
    assert(!user_list_touch(&list, "../x/y.zip", file, temp, backup));
    assert(!user_list_touch(&list, "/abs/y.zip", file, temp, backup));
    assert(!user_list_touch(&list, "no-slash.zip", file, temp, backup));
    assert(!user_list_touch(&list, "a\\b/c.zip", file, temp, backup));
    assert(list.count == 3);

    /* Round trip. */
    UserList again;
    user_list_init(&again, 3);
    assert(user_list_load(&again, file, backup));
    assert(again.count == 3 && !strcmp(again.paths[0], "pgm/e.zip") && !strcmp(again.paths[2], "gba/c.gba"));
    user_list_free(&again);

    /* A damaged primary falls back to the previous good file. */
    write_text(file, "EWLIST1\nnes/ok.nes\nbad");
    user_list_init(&again, 3);
    assert(user_list_load(&again, file, backup));
    assert(again.count == 3);
    user_list_free(&again);

    /* A write failure keeps the in-memory list intact. */
    assert(!user_list_touch(&list, "nes/new.nes", "no-such-dir/x.tsv", "no-such-dir/x.tmp", "no-such-dir/x.bak"));
    assert(list.count == 3 && !user_list_has(&list, "nes/new.nes"));

    /* Duplicates or overlong files are not loaded. */
    write_text(file, "EWLIST1\nnes/a.nes\nnes/a.nes\n");
    write_text(backup, "garbage");
    user_list_init(&again, 3);
    assert(!user_list_load(&again, file, backup) && !again.count);
    write_text(file, "EWLIST1\na/1\na/2\na/3\na/4\n");
    assert(!user_list_load(&again, file, backup));

    user_list_free(&list);
    puts("user lists passed");
    return 0;
}
