/* Finds the player's Metroid file. */
#ifndef FIND_GAME_H
#define FIND_GAME_H

#include <stdbool.h>

typedef struct { unsigned char byte[16]; } NesHeader;

/* Loads the game into `original` (metroid.h). Returns NULL, or what is wrong with the file. */
const char *load_game(const char *path, NesHeader *header);

/* Makes the program's own folder the current one, so that a double-click finds the files next to it. */
void go_to_program_folder(void);

/* Tries every .nes file in the current folder except `skip`. */
bool find_game(const char *skip, NesHeader *header);

#endif
