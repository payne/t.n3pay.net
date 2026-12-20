QUARTO ?= quarto
ED := uv run --script tools/editions.py

# Which site to build: n3pay (t.n3pay.net, into _site/) or ojug (t.ojug.org, into _site-ojug/).
# Each is a Quarto profile, _quarto-$(SITE).yml, and a Wrangler environment.
SITE ?= n3pay
SITES := n3pay ojug
export QUARTO_PROFILE := $(SITE)
WRANGLER_ENV := $(if $(filter n3pay,$(SITE)),,--env $(SITE))

.PHONY: all check gen render pdf redirects preview new publish deploy deploy-all clean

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

deploy: all                        ## build, then upload this SITE to Cloudflare (wrangler.toml)
	npx -y wrangler@4 deploy $(WRANGLER_ENV)

deploy-all:                        ## build and deploy every site, one after the other
	@set -e; for s in $(SITES); do $(MAKE) --no-print-directory deploy SITE=$$s; done

new:                               ## allocate next article ID
	$(ED) new

publish:                           ## mark drafts published when due (DATE=YYYY-MM-DD to try a date)
	$(ED) publish $(DATE)

clean:
	rm -rf _site _site-* .quarto e/*/index.qmd e/_callsigns.md downloads.qmd
