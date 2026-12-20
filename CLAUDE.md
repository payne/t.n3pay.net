# CLAUDE.md

## Session log (required)

Keep `claude-log.md` up to date in every session:

- Add a `## Session N: YYYY-MM-DD` heading at the start of each new session. Below it, add a
  numbered `###` entry for each request, as soon as that request has been handled.
- For each entry, record the request (quote short ones), what was done, the files changed,
  decisions and the reasons for them, any errors or blocked actions, and how the result was
  checked.
- At the end of each session, update the "Open items" list.
- Never rewrite or delete earlier sessions. Only append, or correct a mistake with a note.

## Project basics

- Quarto website for t.N3PAY.net. Build with `make` (see README.md). Quarto is pinned in `mise.toml`.
- The same source also builds t.OJUG.org (`make SITE=ojug`). Site names and addresses live only in
  `_quarto-<site>.yml` (`pub:`). Use `{{< meta pub.host >}}` and the like; never hard-code
  t.n3pay.net in pages or articles.
- Article IDs are `T<n>` with no leading zeros. The folder is `a/T<n>/`. `article-number` must equal n.
- Editions are defined only by `editions/edition-<N>.json`. `e/<N>/index.qmd` is generated: don't edit it.
- Article status: `rough-draft` (not deployed; also set `draft: true`, which `make check` enforces)
  → `draft` (public, noindex) → `published`. Follow the notice-and-objection policy on the About
  page (`about.qmd`). When an article becomes a `draft`, each local person named in it gets an FYI
  email. The notice period is the number of days left in the month minus one (objections are due by
  the second-to-last day). It is published on the last day of the month unless an objection is still
  open. If the email goes out on either of the last two days of a month, it waits until the end of
  the next month. Quotes, opinions attributed to someone, non-public information, and
  anything critical of someone need that person's explicit OK. An edition is held back while any of
  its articles is a `rough-draft`.
- Publishing is automatic: a draft with `notified: YYYY-MM-DD` and no `hold: true` or `TODO` is set
  to `published` by `make publish`. The daily `.github/workflows/publish.yml` runs it and deploys.
  Don't set `status: published` by hand unless asked.
- Articles are attributed to "Claude.ai as prompted by Matt N3PAY". In front matter, use
  `author: - name: {literal: "Claude.ai as prompted by Matt N3PAY"}` so citation tools don't split
  the name. `make new` does this. Edition `editor` stays "Matt N3PAY".
- Contributed articles keep the contributor's byline in the same form, e.g. T8:
  `literal: "Gemini as prompted by Aaron KC0WIH"`. Keep their text; change only formatting, and
  put questions in the editor's note.
