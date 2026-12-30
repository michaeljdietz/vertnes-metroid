/* vertnes-metroid: makes Metroid (NES, USA) a tall-screen game for the vertical NES core.
 *
 *   vertnes-metroid                    finds Metroid among the .nes files next to the program
 *   vertnes-metroid GAME.nes           writes "Metroid (Vertical).nes" next to GAME.nes (or drop the file on the program)
 *   vertnes-metroid GAME.nes NEW.nes   writes NEW.nes
 *
 * The game shows one 256 x 240 room, or two while it scrolls. The tall view is 256 x 344. The 52 lines
 * above and below are worked out here and stored in new banks (convert.c); runtime.s shows them.
 */
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#ifdef _WIN32
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <io.h>
#else
#include <unistd.h>
#endif

#include "common.h"
#include "convert.h"
#include "crc32.h"
#include "find_game.h"

#define VERSION  "1.0.0"
#define NEW_NAME "Metroid (Vertical).nes"
#ifdef _WIN32
#define FOLDER_ENDS "/\\:"
#else
#define FOLDER_ENDS "/"
#endif

static bool wait_at_end;                                                    /* or the window would close at once */

static _Noreturn void leave(int code)
{
    fflush(stdout);
    if (wait_at_end) {
        printf("\nPress Enter to close this window.\n");
        fflush(stdout);
        (void)getchar();
    }
    exit(code);
}

void die(const char *format, ...)
{
    va_list arguments;
    fflush(stdout);
    fprintf(stderr, "ERROR: ");
    va_start(arguments, format);
    vfprintf(stderr, format, arguments);
    va_end(arguments);
    fprintf(stderr, "\n");
    leave(1);
}

static bool started_by_click(int argument_count)
{
#ifdef _WIN32
    DWORD processes[2];                                                     /* alone = the window is its own */
    return argument_count < 3 && _isatty(_fileno(stdin)) && GetConsoleProcessList(processes, 2) < 2;
#else
    return argument_count < 2 && isatty(STDIN_FILENO);
#endif
}

/* the new name in the folder of `path` */
static char *beside(const char *path)
{
    size_t folder = strlen(path);
    while (folder && !strchr(FOLDER_ENDS, path[folder - 1])) folder--;
    char *result = malloc(folder + sizeof NEW_NAME);
    if (!result) die("out of memory");
    memcpy(result, path, folder);
    memcpy(result + folder, NEW_NAME, sizeof NEW_NAME);
    return result;
}

static void write_game(const char *path, NesHeader header, const unsigned char *vertical)
{
    header.byte[4] = VERTICAL_BANKS;
    header.byte[5] = 0;                                                     /* no graphics ROM, as before */
    FILE *file = fopen(path, "wb");
    bool written = file && fwrite(header.byte, sizeof header.byte, 1, file) == 1
                   && fwrite(vertical, VERTICAL_SIZE, 1, file) == 1;
    if (file && fclose(file)) written = false;
    if (!written) die("cannot write the new game file. Is the folder write-protected?");
    printf("\nDone. Your vertical game: %s\n(%u bytes, program CRC %08X)\n",
           path, (unsigned)(sizeof header.byte + VERTICAL_SIZE), crc32(vertical, VERTICAL_SIZE));
}

int main(int argc, char **argv)
{
    static unsigned char vertical[VERTICAL_SIZE];
    const char *new_path = NEW_NAME;
    NesHeader header;

    wait_at_end = started_by_click(argc);
    printf("vertnes-metroid " VERSION "\n");
    if (argc > 3 || (argc > 1 && argv[1][0] == '-')) {
        printf("usage: vertnes-metroid [Metroid.nes [new file.nes]]\n"
               "Without a file name it looks for Metroid next to the program.\n");
        return argc > 3;
    }
    if (argc == 1) {
        go_to_program_folder();
        if (!find_game(NEW_NAME, &header))
            die("Metroid was not found. Put your Metroid (USA) .nes file in the same folder as this program "
                "and start it again");
    } else {
        const char *problem = load_game(argv[1], &header);
        if (problem) die("%s", problem);
        new_path = argc == 3 ? argv[2] : beside(argv[1]);
    }
    convert(vertical);
    write_game(new_path, header, vertical);
    leave(0);
}
