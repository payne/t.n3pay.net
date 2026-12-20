# t.N3PAY.net: publication plan

A small, volunteer ham radio publication about **what local hams are interested in, and what
they're doing**, around Bellevue, Omaha, and the rest of Nebraska. It is built with
[Quarto](https://quarto.org) and published at **https://t.n3pay.net**. The same articles are also
published, under their own name, at **https://t.ojug.org** (see §6).

## 1. Editorial focus

**Audience:** local hams (BARC members and neighbors), newly licensed operators, and curious
non-hams who find us through search.

**What we cover.** The test for any story: *is a local ham doing this, or would one want to?*

| Beat | Examples |
|------|----------|
| Digital modes | Fldigi CW-as-digital (T1), FT8, Winlink, JS8, VarAC |
| Open firmware and hacking | DM-32UV FOSS firmware (T2), M17, OpenGD77, SDR projects |
| Mesh and off-grid | MeshCore / Nebraska Mesh and the N3PAY-BBS (T3), Meshtastic, AREDN |
| On the air | Nets, POTA and SOTA activations, contests, Field Day, satellites |
| Emergency communications | ARES and SKYWARN exercises, go-kits, served-agency drills |
| Getting started | Exam sessions, Elmering, first-radio advice, antenna builds |
| Club and people | Profiles, "what's on your bench", hamfest reports, calendars |

**Finding out what hams are doing**
- Read the club lists (BARC groups.io), Nebraska Mesh Discord, and club nets.
- Run a one-question survey each quarter: *"What are you working on?"*
- Put a standing "send us your story" link on every page.
- Make a habit of asking "can we write that up?" whenever someone shares a project.

**Cadence:** publish articles continuously as they're ready. Roughly monthly, an editor
collects a set of articles into an **edition**.

## 2. Identity: making every article citable

- Every article gets a permanent **ID**: `T` followed by a number with no leading zeros (T1, T2, … T123456), assigned in order
  (`make new`). IDs are never reused or renumbered, and the folder name *is* the ID.
- Permalink: `https://t.n3pay.net/a/<ID>/`. It is short enough to say on the air or write on a QSL card.
- Every article shows a **cite box** with the ID, permalink, editions, and a *Cite as* line, plus
  Quarto's BibTeX appendix and Google Scholar meta tags.
- Every **PDF page footer** carries the ID and permalink, so a single photocopied page can still be
  traced back to the article.
- Editions: `https://t.n3pay.net/e/<N>/`, defined by `editions/edition-<N>.json`.
- Zero-padded spellings (`/a/T01/`, `/a/T0001/`) redirect to the real page, so a mistyped citation still works.
  Listings sort on a numeric `article-number` field, so T10 comes after T9.
- `make check` makes sure each folder matches its ID and permalink, and that editions list only real
  articles. It also warns when an edition contains drafts.

## 3. Site architecture

```
_quarto.yml               site config (navbar, search, RSS, theme, filter)
a/_metadata.yml           every article renders to HTML + PDF (Typst)
a/T1/index.qmd         one folder per article; its assets live beside it
a/_snippets/*.qmd         reusable fragments ({{< include >}})
editions/edition-N.json   edition = ordered list of article IDs (source of truth)
e/N/index.qmd             GENERATED edition page (tools/editions.py gen)
filters/article-meta.lua  cite box + PDF footer + edition membership
styles/                   site.scss (web), print.typ (PDF)
tools/editions.py         check / gen / pdf / new
```

| Need | How |
|------|-----|
| Browse all articles | `articles.qmd`: a searchable, sortable, filterable table listing with categories and an RSS feed |
| View an edition | `e/<N>/`: a table of contents generated from the JSON |
| View one article | `a/<ID>/` |
| Print an article | Each article renders to PDF through Typst (no LaTeX), linked as "PDF (print)" |
| Print an edition | `make pdf` merges the cover and contents with each article PDF into `e/<N>/t-n3pay-edition-<N>.pdf`, with bookmarks |
| Download any PDF | `downloads.qmd` is generated with the edition pages. It lists every edition PDF and every article PDF, newest first |

Edition PDFs are built from the individual article PDFs, so each article looks the same in print
whether you printed it alone or as part of an edition, and its page footer citations still work.

## 4. Quarto features each article demonstrates

| Article | Feature |
|---------|---------|
| T1 Fldigi CW | **Observable JS**: a live Morse timing, length, and bandwidth calculator with a keying plot. **Conditional content** gives the PDF a static table instead. **Tabsets** for Linux, macOS, and Windows setup |
| T2 DM-32UV | **Citations and bibliography** (`references.bib`), a **cross-referenced table** (`@tbl-modes`), **footnotes**, **callouts** |
| T3 MeshCore | **Mermaid diagram** (figure cross-reference), **code annotations**, a shared **include** snippet, **margin notes** on the web that become a callout in print |

## 5. Workflow

1. `make new`: creates `a/TN/index.qmd` with `status: rough-draft` and `draft: true` (not deployed).
2. Write the article. `make preview` shows live HTML.
3. **Notice and objection** (see the About page): resolve every `TODO`, set `status: draft`, and
   remove `draft: true`. Deploy, so the draft is online (noindex). Email an FYI to each local person
   named in it, then add `notified: <date the emails went out>` and push. Quotes, attributed
   opinions, non-public information, and anything critical need an explicit OK first.
4. Publication is automatic: on the last day of the month, the daily workflow sets
   `status: published` and deploys. The notice period is the days left in the month minus one, so
   objections are due by the second-to-last day. If the emails go out on either of the last two
   days of a month, publication waits until the next month's end. While an objection is open, set
   `hold: true`. A draft with a `TODO` is never published automatically. `make check` lists when
   each draft will be published.
5. Add the ID to `editions/edition-N.json` when the edition is ready.
6. `make deploy-all` to build and deploy both sites.

Contributions arrive by email, groups.io, or a pull request in the git repository.

## 6. Hosting (live)

- **Cloudflare Workers static assets, free plan.** The Worker `t-n3pay-net` serves `_site/` at
  https://t.n3pay.net. Deploy with `make deploy`. Static asset requests are free and unlimited.
- DNS: n3pay.net is on Cloudflare. `t.n3pay.net` is a Worker custom domain, so its DNS record and
  TLS certificate are managed automatically.
- **t.ojug.org** is a second, separately branded build of the same source: Worker `t-ojug-org`
  (`[env.ojug]` in `wrangler.toml`) serves `_site-ojug/`. Deploy with `make deploy SITE=ojug`.
  It needs the ojug.org zone on the same Cloudflare account. The site name and address come
  from `_quarto-ojug.yml`, so the cite box, BibTeX, PDF footers, sitemap, and feed all say
  t.ojug.org. An article therefore has two permalinks, one on each site, with the same ID.
- Drafts are public so reviewers can read them, but they have `noindex` set until published.
- **Automatic publishing:** `.github/workflows/publish.yml` runs daily at 11:17 UTC. It runs
  `make publish`, and if any draft was published, it builds and deploys both sites with a
  Cloudflare API token (repository secrets `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID`),
  then pushes the status change to main. Other changes are still deployed by hand.

## 7. Roadmap

- **Now (edition 1):** resolve the TODOs in T1 to T3. Get the demo date and 40 m net details
  from Jim KX0U and Larry W0PYA, Devin N6YXL's results, and quotes from the mesh operators.
- **Next:** a QR code on each PDF linking to the permalink, an events calendar page, comments
  (giscus), author pages listed by call sign, and a "What are you working on?" form.
- **Later:** an EPUB for each edition, an audio "read on the net" version, and announcing new
  articles through N3PAY-BBS on the mesh.
