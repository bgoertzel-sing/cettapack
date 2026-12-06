# kernel/joint_bounds: standalone build (gcc; no dependency on the rest of cettapack)
CC ?= gcc
CFLAGS ?= -O2 -Wall -Wextra -fPIC
SRC = jb_lp.c jb_vertex.c jb_exact.c
all: build/libjb.so build/jb_bench
build/libjb.so: $(SRC) jb.h
	mkdir -p build
	$(CC) $(CFLAGS) -shared -o $@ $(SRC) -lm
clean:
	rm -rf build
.PHONY: all clean
build/jb_bench: jb_bench.c $(SRC) jb.h
	mkdir -p build
	$(CC) $(CFLAGS) -o $@ jb_bench.c $(SRC) -lm
