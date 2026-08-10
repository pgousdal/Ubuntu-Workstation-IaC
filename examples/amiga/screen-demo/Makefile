BUILD := build
CC ?= m68k-amigaos-gcc
.PHONY: all clean
all:
	mkdir -p $(BUILD)/bin $(BUILD)/images $(BUILD)/maps $(BUILD)/symbols $(BUILD)/listings $(BUILD)/logs
	$(CC) -Os -m68000 -ffreestanding -nostdlib -Wl,-Map,$(BUILD)/maps/screen.map -o $(BUILD)/bin/screen main.c
clean:
	rm -rf $(BUILD)
