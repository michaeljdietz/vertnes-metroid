#ifdef _WIN32
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#else
#define _DEFAULT_SOURCE                                                     /* readlink */
#define _DARWIN_C_SOURCE
#include <dirent.h>
#include <limits.h>
#include <stdlib.h>
#include <unistd.h>
#ifdef __APPLE__
#include <mach-o/dyld.h>
#endif
#endif
#include <ctype.h>
#include <stdio.h>
#include <string.h>

#include "crc32.h"
#include "find_game.h"
#include "metroid.h"

enum { MAX_PATH_LENGTH = 32768 };
static const unsigned ORIGINAL_CRC = 0x70080810u;                           /* Metroid (USA) without the header */

const char *load_game(const char *path, NesHeader *header)
{
    FILE *file = fopen(path, "rb");
    if (!file) return "cannot open this file";
    size_t header_size = fread(header->byte, 1, sizeof header->byte, file);
    size_t size = fread(original, 1, sizeof original, file);
    fclose(file);

    if (header_size >= 2 && !memcmp(header->byte, "PK", 2))
        return "this is a .zip file; unpack it first and use the .nes file inside";
    if (header_size != sizeof header->byte || memcmp(header->byte, "NES\x1A", 4))
        return "this is not an NES game file (.nes)";
    if (size != sizeof original) return "this is not Metroid (the file is too short)";
    if (crc32(original, sizeof original) != ORIGINAL_CRC)
        return "this is not the US version of Metroid, or it was changed. The program needs an unchanged Metroid (USA)";
    return NULL;
}

/* ---- folders ---- */
#ifdef _WIN32
void go_to_program_folder(void)
{
    static wchar_t path[MAX_PATH_LENGTH];
    DWORD length = GetModuleFileNameW(NULL, path, MAX_PATH_LENGTH - 1);
    wchar_t *end = length ? wcsrchr(path, L'\\') : NULL;
    if (end) {
        *end = 0;
        SetCurrentDirectoryW(path);
    }
}

/* The pattern is relative, so the folder's own name may have any letters. */
static void for_each_file(void (*visit)(const char *name, void *context), void *context)
{
    WIN32_FIND_DATAA entry;
    HANDLE search = FindFirstFileA("*", &entry);
    if (search == INVALID_HANDLE_VALUE) return;
    do visit(entry.cFileName, context); while (FindNextFileA(search, &entry));
    FindClose(search);
}
#else
static bool program_path(char *path, size_t size)
{
#ifdef __APPLE__
    static char unresolved[MAX_PATH_LENGTH];
    uint32_t unresolved_size = sizeof unresolved;
    return size >= PATH_MAX && !_NSGetExecutablePath(unresolved, &unresolved_size) && realpath(unresolved, path);
#else
    ssize_t length = readlink("/proc/self/exe", path, size - 1);
    if (length <= 0) return false;
    path[length] = 0;
    return true;
#endif
}

void go_to_program_folder(void)
{
    static char path[MAX_PATH_LENGTH];
    char *end = program_path(path, sizeof path) ? strrchr(path, '/') : NULL;
    if (!end || end == path) return;
    *end = 0;
    if (chdir(path)) perror(path);                                          /* then look in the current folder */
}

static void for_each_file(void (*visit)(const char *name, void *context), void *context)
{
    DIR *folder = opendir(".");
    if (!folder) return;
    for (struct dirent *entry; (entry = readdir(folder));) visit(entry->d_name, context);
    closedir(folder);
}
#endif

/* ---- search ---- */
typedef struct {
    const char *skip;
    NesHeader *header;
    bool found;
    int others;                                                             /* .nes files that are not it */
    char last_other[1024];
    const char *reason;
} Search;

static bool is_nes_file(const char *name)
{
    size_t length = strlen(name);
    const char *ending = ".nes";
    if (length <= 4) return false;
    for (int i = 0; i < 4; i++) if (tolower((unsigned char)name[length - 4 + (size_t)i]) != ending[i]) return false;
    return true;
}

static void try_file(const char *name, void *context)
{
    Search *search = context;
    if (search->found || !is_nes_file(name) || !strcmp(name, search->skip)) return;
    const char *problem = load_game(name, search->header);
    if (!problem) {
        search->found = true;
        printf("Found %s\n", name);
        return;
    }
    search->others++;
    search->reason = problem;
    snprintf(search->last_other, sizeof search->last_other, "%s", name);
}

bool find_game(const char *skip, NesHeader *header)
{
    Search search = { .skip = skip, .header = header };
    for_each_file(try_file, &search);
    if (!search.found && search.others == 1) printf("%s: %s.\n", search.last_other, search.reason);
    return search.found;
}
