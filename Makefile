QUARTO ?= quarto
ED := uv run --script tools/editions.py

.PHONY: all check gen render pdf preview new clean

all: check gen render pdf          ## full build into _site/

check:                             ## validate IDs and edition JSON
	$(ED) check

gen:                               ## editions/*.json -> e/<N>/index.qmd
	$(ED) gen

render: gen
	$(QUARTO) render

pdf:                               ## merge per-edition PDFs (after render)
	$(ED) pdf

preview: gen
	$(QUARTO) preview

new:                               ## allocate next article ID
	$(ED) new

clean:
	rm -rf _site .quarto e/*/index.qmd
