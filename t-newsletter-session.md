# `t` Newsletter Planning Session

*December 9, 2026*

---

## 1. What could `t` stand for?

**Question:** I'm thinking of writing a ham radio newsletter called `t` where myself and other hams will both write articles and talk about bookmarks/pointers to other articles. `t` might stand for transmission, talk, technology.... what else might `t` stand for?

**Answer:**

Here are some ham-flavored options, grouped loosely:

**Radio-native**
- **Traffic**: the NTS/ARES word for formal messages, and it doubles as "what's moving through the newsletter."
- **Tuning** / **Tuned**: finding the right signal among the noise, which fits a bookmark-curation section well.
- **Transceiver**: you both transmit (your articles) and receive (pointers to others' work).
- **Tower**, **Tropo**, **Takeoff angle**: deeper-cut radio terms for readers who'll get the joke.
- **Third-party**: the FCC term for passing messages on behalf of others, a nod to the link-sharing.
- **TX/RX**: if `t` stands for both, the newsletter is a two-way contact.

**Community & conversation**
- **Tribe**, **Team**, **Together**
- **Ticket**: slang for your license.
- **Thread**: works for both conversation and connecting links.
- **Tales**: stories from the shack, POTA activations, contests.

**Making & learning**
- **Tinker** / **Tinkerers**: covers the homebrew, SDR, Pi, and ESP32 crowd.
- **Toolkit**, **Trial**, **Test** (as in "test, test, this is N3PAY").
- **Tips & Tricks**

**Classic & playful**
- **Telegraph**: a nod to CW heritage, and newspapers have used the name for 150 years.
- **Tap**: a CW key tap, and "tap into" good content.
- **Tidbits**: a good fit for the bookmarks side.
- **Tuesday**: if it publishes weekly, a fixed day is simple branding.

**Two ways to use it**
1. Don't define `t` at all, and let each issue's masthead suggest a different meaning ("t is for Tropo this week"). That gives you a running gag and a small, fun job for contributors.
2. Split the format by letter, for example **Transmissions** for original articles and **Tuned In** for curated links. That gives the newsletter a built-in two-section structure that matches the plan.

Favorites for this concept: **Traffic** and **Transceiver**, because they mirror the write-plus-share idea.

---

## 2. What FOSS tool should I use to write and publish it?

**Question:** What is a good FOSS for writing articles? Mathematics notation, graphs, output as PDF or HTML, publish monthly, permanent URLs for articles. Can print individual articles or the whole month's edition.

**Answer:**

**Quarto** (https://quarto.org) is the best fit. It's open source (MIT), and contributors write articles in Markdown. It covers the requirements like this:

- **Math:** Use LaTeX syntax (`$E = mc^2$`, `$$...$$`). In HTML it's rendered with MathJax or KaTeX, and in PDF it's typeset natively.
- **Graphs:** Mermaid and Graphviz diagrams work out of the box. Python, R, or Julia code cells can also run at render time, so a matplotlib plot of SWR or a propagation chart is generated from data instead of pasted in as a screenshot.
- **HTML + PDF from one source:** A website project builds the HTML site, and the same `.qmd` file can also render to PDF through LaTeX or Typst. Quarto 1.9 (March 2026) added Typst book projects and article layouts, plus experimental PDF/A and PDF/UA accessibility support. Typst is much faster and easier to theme than LaTeX, and Quarto ships with it built in, so there's nothing extra to install.
- **Monthly cadence:** Website "listings" automatically build index pages, archive pages, and an RSS feed from article front matter (date, author, categories). Draft handling lets you stage next month's articles before they go live.
- **Printing:**
  - *One article:* each article gets a "Download PDF" link alongside its HTML version.
  - *A whole issue:* make a small Quarto book project per month whose chapters are that month's articles. It renders to a single PDF with a cover, table of contents, and page numbers.

### Permanent URLs

These come from your folder layout, since Quarto maps paths straight to URLs. For example:

```
articles/2027/01/end-fed-antenna-math/index.qmd  →  /articles/2027/01/end-fed-antenna-math/
issues/2027-01/                                  →  /issues/2027-01/  (+ t-2027-01.pdf)
```

Put the date in the path, never rename a published folder, and add a `doi`-style ID or short slug in front matter if you want something citable. Quarto also supports page `aliases`, so if you ever do move a page, the old URL redirects.

### Workflow for multiple hams

Keep it all in a Git repo. Contributors send articles as pull requests, a GitHub Action runs `quarto render`, and the result deploys to Cloudflare Pages, Netlify, or GitHub Pages for free. The bookmarks/pointers column can be a single `.qmd` per issue, or a YAML file of links that a listing renders.

### Alternatives worth knowing about

| Tool | Strengths | Weaknesses |
|---|---|---|
| **Typst alone** | Beautiful PDFs, simple syntax | HTML export is still experimental, so it's weak on the web side |
| **Hugo or Zola + Pandoc** | Great websites | PDFs become a separate pipeline you build yourself |
| **Sphinx / Jupyter Book (MyST)** | Strong math and cross-references | Feels more like documentation than a magazine |
| **LaTeX** | Best print quality | Poor fit for web output and for contributors who don't use LaTeX |

### Possible next step

Sketch a starter repo layout for `t`: the `_quarto.yml`, an article template, a monthly issue book, and the GitHub Action to deploy it.

---

### Sources

- [Quarto 1.9 release notes](https://quarto.org/docs/blog/posts/2026-03-24-1.9-release)
- [Quarto Typst Basics](https://quarto.org/docs/output-formats/typst.html)
- [Download Quarto](https://quarto.org/docs/download)
