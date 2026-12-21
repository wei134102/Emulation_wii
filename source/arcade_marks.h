#ifndef EW_ARCADE_MARKS_H
#define EW_ARCADE_MARKS_H
#include "catalog.h"

typedef struct { char *path; RomStatus status; } ArcadeMark;
typedef struct { ArcadeMark *entries; size_t count; } ArcadeMarks;

void arcade_marks_free(ArcadeMarks *marks);
bool arcade_marks_load(ArcadeMarks *marks, const char *path, const char *backup);
RomStatus arcade_marks_get(const ArcadeMarks *marks, const char *path);
bool arcade_marks_edit(ArcadeMarks *marks, const char *path, RomStatus status,
                       const char *file, const char *temp, const char *backup);
#endif
