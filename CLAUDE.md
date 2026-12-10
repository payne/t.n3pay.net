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
- Don't publish an article until everyone named in it has reviewed it.
- Articles are attributed to "Claude.ai as prompted by Matt N3PAY". In front matter, use
  `author: - name: {literal: "Claude.ai as prompted by Matt N3PAY"}` so citation tools don't split
  the name. `make new` does this. Edition `editor` stays "Matt N3PAY".
