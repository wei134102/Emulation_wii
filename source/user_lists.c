#include "user_lists.h"

#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define LIST_MAGIC "EWLIST1\n"
enum { LIST_PATH = 512 };

void user_list_init(UserList *list, size_t limit) {
    *list = (UserList){.limit = limit};
}

void user_list_free(UserList *list) {
    for (size_t i = 0; i < list->count; ++i) free(list->paths[i]);
    free(list->paths);
    const size_t limit = list->limit;
    *list = (UserList){.limit = limit};
}

static bool valid_path(const char *path) {
    if (!path || !*path || strlen(path) >= LIST_PATH || !strchr(path, '/')) return false;
    bool start = true;
    for (const unsigned char *p = (const unsigned char *)path; *p; ++p) {
        if (*p < 32 || *p == 127 || *p == ':' || *p == '\\') return false;
        if (start && (*p == '/' || *p == '.')) return false;
        start = *p == '/';
    }
    return !start;
}

size_t user_list_rank(const UserList *list, const char *path) {
    for (size_t i = 0; i < list->count; ++i)
        if (!strcmp(list->paths[i], path)) return i;
    return (size_t)-1;
}

bool user_list_has(const UserList *list, const char *path) {
    return user_list_rank(list, path) != (size_t)-1;
}

static bool copy_list(UserList *out, const UserList *in) {
    user_list_init(out, in->limit);
    if (!in->count) return true;
    out->paths = calloc(in->count, sizeof(*out->paths));
    if (!out->paths) return false;
    for (size_t i = 0; i < in->count; ++i) {
        out->paths[i] = strdup(in->paths[i]);
        if (!out->paths[i]) { out->count = i; user_list_free(out); return false; }
    }
    out->count = in->count;
    return true;
}

/* Insert at the front, dropping any older copy and anything beyond the limit. */
static bool push_front(UserList *list, const char *path) {
    const size_t old = user_list_rank(list, path);
    if (old != (size_t)-1) {
        char *keep = list->paths[old];
        memmove(list->paths + 1, list->paths, old * sizeof(*list->paths));
        list->paths[0] = keep;
        return true;
    }
    if (!list->limit) return false;
    char *copy = strdup(path);
    if (!copy) return false;
    if (list->count >= list->limit) {
        free(list->paths[--list->count]);
    } else {
        char **rows = realloc(list->paths, (list->count + 1) * sizeof(*rows));
        if (!rows) { free(copy); return false; }
        list->paths = rows;
    }
    memmove(list->paths + 1, list->paths, list->count * sizeof(*list->paths));
    list->paths[0] = copy;
    ++list->count;
    return true;
}

static bool remove_path(UserList *list, const char *path) {
    const size_t i = user_list_rank(list, path);
    if (i == (size_t)-1) return false;
    free(list->paths[i]);
    --list->count;
    memmove(list->paths + i, list->paths + i + 1, (list->count - i) * sizeof(*list->paths));
    return true;
}

static bool read_list(UserList *out, const char *filename) {
    FILE *f = fopen(filename, "rb");
    if (!f) return false;
    UserList fresh;
    user_list_init(&fresh, out->limit);
    char line[LIST_PATH + 4];
    bool ok = fgets(line, sizeof(line), f) && !strcmp(line, LIST_MAGIC);
    /* File order is newest first; append in order without reordering. */
    while (ok && fgets(line, sizeof(line), f)) {
        const size_t n = strlen(line);
        if (n < 2 || line[n - 1] != '\n') { ok = false; break; }
        line[n - 1] = 0;
        if (!valid_path(line) || user_list_has(&fresh, line) || fresh.count >= fresh.limit) { ok = false; break; }
        char **rows = realloc(fresh.paths, (fresh.count + 1) * sizeof(*rows));
        if (!rows) { ok = false; break; }
        fresh.paths = rows;
        fresh.paths[fresh.count] = strdup(line);
        if (!fresh.paths[fresh.count]) { ok = false; break; }
        ++fresh.count;
    }
    ok = ok && !ferror(f);
    fclose(f);
    if (!ok) { user_list_free(&fresh); return false; }
    user_list_free(out);
    *out = fresh;
    return true;
}

bool user_list_load(UserList *list, const char *file, const char *backup) {
    return read_list(list, file) || read_list(list, backup);
}

static bool write_list(const UserList *list, const char *path, const char *temp, const char *backup) {
    FILE *f = fopen(temp, "wb");
    if (!f) return false;
    bool ok = fputs(LIST_MAGIC, f) >= 0;
    for (size_t i = 0; ok && i < list->count; ++i) ok = fprintf(f, "%s\n", list->paths[i]) >= 0;
    if (fclose(f) || !ok) goto failed;
    FILE *old = fopen(path, "rb");
    const bool had_old = old != NULL;
    if (had_old) {
        fclose(old);
        if (remove(backup) && errno != ENOENT) goto failed;
        if (rename(path, backup)) goto failed;
    }
    if (!rename(temp, path)) return true;
    if (had_old) (void)rename(backup, path);
failed:
    (void)remove(temp);
    return false;
}

static bool commit(UserList *list, UserList *fresh, const char *file, const char *temp, const char *backup) {
    if (!write_list(fresh, file, temp, backup)) { user_list_free(fresh); return false; }
    user_list_free(list);
    *list = *fresh;
    return true;
}

bool user_list_toggle(UserList *list, const char *path, const char *file, const char *temp, const char *backup) {
    if (!valid_path(path)) return false;
    UserList fresh;
    if (!copy_list(&fresh, list)) return false;
    if (!remove_path(&fresh, path) && !push_front(&fresh, path)) { user_list_free(&fresh); return false; }
    return commit(list, &fresh, file, temp, backup);
}

bool user_list_touch(UserList *list, const char *path, const char *file, const char *temp, const char *backup) {
    if (!valid_path(path)) return false;
    UserList fresh;
    if (!copy_list(&fresh, list) || !push_front(&fresh, path)) { user_list_free(&fresh); return false; }
    return commit(list, &fresh, file, temp, backup);
}
