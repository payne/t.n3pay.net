QUARTO ?= quarto
ED := uv run --script tools/editions.py

.PHONY: all check gen render pdf redirects preview new clean

all: check gen render pdf redirects ## full build into _site/

check:                             ## validate IDs and edition JSON
	$(ED) check

gen:                               ## editions/*.json -> e/<N>/index.qmd
	$(ED) gen

render: gen
	$(QUARTO) render

pdf:                               ## merge per-edition PDFs (after render)
	$(ED) pdf

redirects:                         ## /a/T0001/ etc. -> /a/T1/ (after render)
	$(ED) redirects

preview: gen
	$(QUARTO) preview

new:                               ## allocate next article ID
	$(ED) new

clean:
	rm -rf _site .quarto e/*/index.qmd downloads.qmd
