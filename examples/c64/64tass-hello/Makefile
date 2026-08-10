BUILD := build
.PHONY: all clean
all: $(BUILD)/bin/hello.prg
$(BUILD)/bin/hello.prg: main.asm
	mkdir -p $(BUILD)/bin $(BUILD)/images $(BUILD)/maps $(BUILD)/symbols $(BUILD)/listings $(BUILD)/logs
	64tass --cbm-prg -L $(BUILD)/listings/hello.lst --labels=$(BUILD)/symbols/hello.lbl -o $@ $<
	retro-prg-info $@
clean:
	rm -rf $(BUILD)
