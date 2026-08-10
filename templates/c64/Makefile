BUILD := build
.PHONY: all clean
all: $(BUILD)/bin/app.prg
$(BUILD)/bin/app.prg: src/main.c
	mkdir -p $(BUILD)/bin $(BUILD)/images $(BUILD)/maps $(BUILD)/symbols $(BUILD)/listings $(BUILD)/logs
	cl65 -t c64 -m $(BUILD)/maps/app.map -Ln $(BUILD)/symbols/app.lbl -o $@ $<
clean:
	rm -rf $(BUILD)
