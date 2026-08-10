BUILD := build
.PHONY: all clean
all: $(BUILD)/bin/hello.prg
$(BUILD)/bin/hello.prg: main.s
	mkdir -p $(BUILD)/bin $(BUILD)/images $(BUILD)/maps $(BUILD)/symbols $(BUILD)/listings $(BUILD)/logs
	ca65 -l $(BUILD)/listings/hello.lst -o $(BUILD)/hello.o $<
	ld65 -C /usr/share/cc65/cfg/c64-asm.cfg -m $(BUILD)/maps/hello.map -Ln $(BUILD)/symbols/hello.lbl -o $@ $(BUILD)/hello.o
	retro-prg-info $@
clean:
	rm -rf $(BUILD)
