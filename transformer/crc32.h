#ifndef CRC32_H
#define CRC32_H

#include <stddef.h>

static inline unsigned crc32(const unsigned char *data, size_t size)
{
    unsigned crc = ~0u;
    while (size--) {
        crc ^= *data++;
        for (int bit = 0; bit < 8; bit++) crc = crc >> 1 ^ (crc & 1u ? 0xEDB88320u : 0u);
    }
    return ~crc;
}

#endif
