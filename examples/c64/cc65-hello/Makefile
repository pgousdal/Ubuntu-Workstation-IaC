BUILD := build
.PHONY: all clean
all: $(BUILD)/bin/hello.prg
$(BUILD)/bin/hello.prg: main.c
	mkdir -p $(BUILD)/bin $(BUILD)/images $(BUILD)/maps $(BUILD)/symbols $(BUILD)/listings $(BUILD)/logs
	cl65 -t c64 -m $(BUILD)/maps/hello.map -Ln $(BUILD)/symbols/hello.lbl -o $@ $<
	retro-prg-info $@
clean:
	rm -rf $(BUILD)
	rm -f main.o
