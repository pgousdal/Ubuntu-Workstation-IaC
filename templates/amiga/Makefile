BUILD := build
TOOLCHAIN_ROOT ?= $(HOME)/.local/share/ubuntu-workstation-iac/toolchains/amiga
CC := $(TOOLCHAIN_ROOT)/bin/m68k-amigaos-gcc
CPU ?= 68000
.PHONY: all clean debug
all: $(BUILD)/bin/app
debug: CFLAGS += -O0 -g
debug: all
$(BUILD)/bin/app: src/main.c
	mkdir -p $(BUILD)/bin $(BUILD)/images $(BUILD)/maps $(BUILD)/symbols $(BUILD)/listings $(BUILD)/logs
	$(CC) -m$(CPU) $(CFLAGS) -Wl,-Map,$(BUILD)/maps/app.map -o $@ $<
clean:
	rm -rf $(BUILD)
