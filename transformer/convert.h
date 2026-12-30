/* Builds the vertical game from the original. */
#ifndef CONVERT_H
#define CONVERT_H

enum { VERTICAL_SIZE = 0x40000, VERTICAL_BANKS = 16 };

/* `original` (metroid.h) has to be filled. `vertical` has VERTICAL_SIZE bytes. */
void convert(unsigned char *vertical);

#endif
