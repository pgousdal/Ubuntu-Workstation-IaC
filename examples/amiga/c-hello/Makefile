BUILD := build
CC ?= m68k-amigaos-gcc
CFLAGS ?= -Os -m68000 -ffreestanding
.PHONY: all clean
all: $(BUILD)/bin/hello
$(BUILD)/bin/hello: main.c
	mkdir -p $(BUILD)/bin $(BUILD)/images $(BUILD)/maps $(BUILD)/symbols $(BUILD)/listings $(BUILD)/logs
	$(CC) $(CFLAGS) -nostdlib -Wl,-Map,$(BUILD)/maps/hello.map -o $@ $<
	$(CC) $(CFLAGS) -S -o $(BUILD)/listings/hello.s $<
clean:
	rm -rf $(BUILD)
