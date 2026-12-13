/* Freestanding Wasm target only. No system libc is linked into the page. */
#ifndef SIM_STRING_H
#define SIM_STRING_H
#include <stddef.h>
void *memcpy(void *restrict dst, const void *restrict src, size_t n);
void *memset(void *dst, int value, size_t n);
#endif
