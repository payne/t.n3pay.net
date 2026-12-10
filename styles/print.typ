// Shared print styling for article and edition PDFs (Typst).
// The per-article footer (ID + permalink) is injected by filters/article-meta.lua.
#set par(justify: true)
#show link: set text(fill: rgb("#1d4e89"))
#show heading.where(level: 2): set text(fill: rgb("#1d4e89"))
#show raw.where(block: true): set text(size: 8.5pt)
