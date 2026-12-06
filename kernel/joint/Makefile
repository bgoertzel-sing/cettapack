# kernel/joint: joint-subgraph tier (S1).  Standalone; not part of the cettapack host build.
CC ?= gcc
CFLAGS ?= -O2 -Wall -Wextra -std=c11 -fPIC
OUT ?= build
all: $(OUT)/libjsg.so $(OUT)/jsg_bench
$(OUT)/libjsg.so: jsg.c jsg.h
	mkdir -p $(OUT) && $(CC) $(CFLAGS) -shared -o $@ jsg.c -lm
$(OUT)/jsg_bench: jsg_bench.c jsg.c jsg.h
	mkdir -p $(OUT) && $(CC) $(CFLAGS) -o $@ jsg_bench.c jsg.c -lm
clean:
	rm -rf $(OUT)
.PHONY: all clean
