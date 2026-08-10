BUILD := build
.PHONY: all clean
all:
	mkdir -p $(BUILD)/bin $(BUILD)/images $(BUILD)/maps $(BUILD)/symbols $(BUILD)/listings $(BUILD)/logs
	acme --report $(BUILD)/maps/screen.report --symbollist $(BUILD)/symbols/screen.lbl main.asm
clean:
	rm -rf $(BUILD)
