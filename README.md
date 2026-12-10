# t.N3PAY.net

Source for **https://t.n3pay.net**, a local ham radio publication built with [Quarto](https://quarto.org).
For the editorial and technical plan, see [PLAN.md](PLAN.md).

## Requirements

- Quarto 1.6 or newer. Quarto includes Typst and Pandoc, so you don't need LaTeX.
- `quarto install chrome-headless-shell`, so Mermaid diagrams render in PDFs.
- [uv](https://docs.astral.sh/uv/). `tools/editions.py` declares its own dependencies (pyyaml, pypdf).

## Build

```bash
make all        # check → generate edition pages → quarto render → merge edition PDFs
make preview    # live preview while writing
make new        # allocate the next article ID (a/T000N/index.qmd)
make check      # validate IDs, permalinks, and editions/*.json
```

If Quarto isn't on your PATH, run, for example, `make all QUARTO="mise exec aqua:quarto-dev/quarto-cli@latest -- quarto"`.

The output goes to `_site/`. Deploy that directory.

## Key URLs

| | |
|---|---|
| Article | `/a/<ID>/` (HTML), `/a/<ID>/index.pdf` (print) |
| Edition | `/e/<N>/`, `/e/<N>/t-n3pay-edition-<N>.pdf` |
| All articles | `/articles.html` (RSS feed: `/articles.xml`) |
