/* helper_double.c - sw/board/rabbit_io.c whole, with its own main(), signals and lock, on a PC: /dev/mem is the file mem.bin in the current folder. For tb/test_helper.py.   gcc -DSOURCE='"..."' */
#define _GNU_SOURCE
#include <fcntl.h>
#include <string.h>
#include <unistd.h>
static int d_open(const char *p, int f) { return open(strcmp(p, "/dev/mem") ? p : "mem.bin", f & ~O_SYNC); }
#define open(p, f) d_open(p, f)
#include SOURCE
