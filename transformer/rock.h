/* What lies above and below a screen: the next room of a shaft, or rock that goes on like the area's own. */
#ifndef ROCK_H
#define ROCK_H

#include "metroid.h"

enum { STRIP_ROWS = 4 };                                                    /* block rows added on each side */
typedef Block StripBlocks[STRIP_ROWS][COLUMNS];                             /* top row first */

void learn_area(Area area);                                                 /* before the first make_strip of an area */
bool make_strip(int x, int y, Side side, StripBlocks strip);                /* true: a real room */

#endif
