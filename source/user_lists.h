#ifndef EW_USER_LISTS_H
#define EW_USER_LISTS_H
#include <stdbool.h>
#include <stddef.h>

/* Ordered list of ROM relative paths (favorites, recent). Index 0 is newest. */
typedef struct { char **paths; size_t count, limit; } UserList;

void user_list_init(UserList *list, size_t limit);
void user_list_free(UserList *list);
bool user_list_has(const UserList *list, const char *path);
/* Position of path (0 = newest), or (size_t)-1 when absent. */
size_t user_list_rank(const UserList *list, const char *path);
bool user_list_load(UserList *list, const char *file, const char *backup);
/* Both mutate a copy first and write it; on any failure the list and files keep the old data. */
bool user_list_toggle(UserList *list, const char *path, const char *file, const char *temp, const char *backup);
bool user_list_touch(UserList *list, const char *path, const char *file, const char *temp, const char *backup);
#endif
