BUILD := build
CC ?= m68k-amigaos-gcc
.PHONY: all clean
all:
	mkdir -p $(BUILD)/bin $(BUILD)/images $(BUILD)/maps $(BUILD)/symbols $(BUILD)/listings $(BUILD)/logs
	$(CC) -m68000 -nostdlib -Wl,-Map,$(BUILD)/maps/hello.map -o $(BUILD)/bin/hello main.s
	$(CC) -m68000 -c -Wa,-al=$(BUILD)/listings/hello.lst -o $(BUILD)/hello.o main.s
clean:
	rm -rf $(BUILD)
