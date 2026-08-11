BUILD := build

.PHONY: all clean
all: $(BUILD)/document.pdf

$(BUILD)/document.pdf: main.tex references.bib
	mkdir -p $(BUILD)
	latexmk -pdf -interaction=nonstopmode -halt-on-error -outdir=$(BUILD) -jobname=document main.tex

clean:
	rm -rf $(BUILD)
