#include "arcade_marks.h"

#include <errno.h>
#include <stdlib.h>
#include <string.h>

#define MARK_MAGIC "EWARCADE1\n"
enum { MARK_LIMIT = 2048, MARK_PATH = 512 };

void arcade_marks_free(ArcadeMarks *marks) {
    for (size_t i = 0; i < marks->count; ++i) free(marks->entries[i].path);
    free(marks->entries);
    *marks = (ArcadeMarks){0};
}

static size_t lower(const ArcadeMarks *marks, const char *path) {
    size_t lo = 0, hi = marks->count;
    while (lo < hi) {
        size_t mid = lo + (hi - lo) / 2;
        if (strcmp(marks->entries[mid].path, path) < 0) lo = mid + 1;
        else hi = mid;
    }
    return lo;
}

static bool valid_path(const char *path) {
    if (!path || !*path || strlen(path) >= MARK_PATH || !strchr(path, '/')) return false;
    bool start = true;
    for (const unsigned char *p = (const unsigned char *)path; *p; ++p) {
        if (*p < 32 || *p == 127 || *p == ':' || *p == '\\') return false;
        if (start && (*p == '/' || *p == '.')) return false;
        start = *p == '/';
    }
    return !start;
}

RomStatus arcade_marks_get(const ArcadeMarks *marks, const char *path) {
    const size_t i = lower(marks, path);
    return i < marks->count && !strcmp(marks->entries[i].path, path) ?
        marks->entries[i].status : ROM_NO_STATUS;
}

static bool set_mark(ArcadeMarks *marks, const char *path, RomStatus status) {
    const size_t i = lower(marks, path);
    if (i < marks->count && !strcmp(path, marks->entries[i].path)) {
        if (status) marks->entries[i].status = status;
        else {
            free(marks->entries[i].path);
            --marks->count;
            memmove(marks->entries+i, marks->entries+i+1, (marks->count-i)*sizeof(ArcadeMark));
        }
        return true;
    }
    if (!status) return true;
    if (marks->count >= MARK_LIMIT) return false;
    char *copy = malloc(strlen(path)+1);
    if (!copy) return false;
    memcpy(copy, path, strlen(path)+1);
    ArcadeMark *rows = realloc(marks->entries, (marks->count+1)*sizeof(*rows));
    if (!rows) { free(copy); return false; }
    marks->entries = rows;
    memmove(rows+i+1, rows+i, (marks->count-i)*sizeof(*rows));
    rows[i] = (ArcadeMark){copy, status};
    ++marks->count;
    return true;
}

static bool read_marks(ArcadeMarks *out, const char *filename) {
    FILE *f = fopen(filename, "rb");
    if (!f) return false;
    ArcadeMarks fresh = {0};
    char line[MARK_PATH+4];
    bool ok = fgets(line, sizeof(line), f) && !strcmp(line, MARK_MAGIC);
    while (ok && fgets(line, sizeof(line), f)) {
        const size_t n = strlen(line);
        if (n < 4 || line[n-1] != '\n' || line[1] != '\t' ||
            line[0] < '1' || line[0] > '0'+ROM_ISSUE) { ok = false; break; }
        line[n-1] = 0;
        if (!valid_path(line+2) || arcade_marks_get(&fresh, line+2) ||
            !set_mark(&fresh, line+2, (RomStatus)(line[0]-'0'))) { ok = false; break; }
    }
    ok = ok && !ferror(f);
    fclose(f);
    if (!ok) { arcade_marks_free(&fresh); return false; }
    arcade_marks_free(out);
    *out = fresh;
    return true;
}

bool arcade_marks_load(ArcadeMarks *marks, const char *path, const char *backup) {
    return read_marks(marks, path) || read_marks(marks, backup);
}

static bool write_marks(const ArcadeMarks *marks, const char *path,
                        const char *temp, const char *backup) {
    FILE *f = fopen(temp, "wb");
    if (!f) return false;
    bool ok = fputs(MARK_MAGIC, f) >= 0;
    for (size_t i = 0; ok && i < marks->count; ++i)
        ok = fprintf(f, "%d\t%s\n", marks->entries[i].status, marks->entries[i].path) >= 0;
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

bool arcade_marks_edit(ArcadeMarks *marks, const char *path, RomStatus status,
                       const char *file, const char *temp, const char *backup) {
    if (!valid_path(path) || (unsigned)status > ROM_ISSUE) return false;
    if (arcade_marks_get(marks,path) == status) return true;
    ArcadeMarks fresh = {0};
    for (size_t i = 0; i < marks->count; ++i) {
        const ArcadeMark *m = &marks->entries[i];
        if (!set_mark(&fresh,m->path,m->status)) goto failed;
    }
    if (!set_mark(&fresh,path,status) || !write_marks(&fresh,file,temp,backup)) goto failed;
    arcade_marks_free(marks);
    *marks = fresh;
    return true;
failed:
    arcade_marks_free(&fresh);
    return false;
}
