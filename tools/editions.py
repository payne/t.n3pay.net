#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml>=6", "pypdf>=5"]
# ///
"""Edition tooling for t.N3PAY.net.

  check  validate article IDs and editions/edition-*.json
  gen    write e/<N>/index.qmd for every edition (run before `quarto render`)
  pdf    merge the rendered cover and article PDFs into _site/e/<N>/t-n3pay-edition-<N>.pdf
  redirects  write _site/a/T01/, T001/, T0001/ … pages that redirect to the real /a/T1/
  new    allocate the next article ID and create a/<ID>/index.qmd

editions/edition-<N>.json is the single source of truth for what is in an edition.
"""
from __future__ import annotations

import datetime as dt
import json
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
ARTICLES = ROOT / "a"
EDITIONS = ROOT / "editions"
EDITION_PAGES = ROOT / "e"
SITE = ROOT / "_site"
BASE_URL = "https://t.n3pay.net"
ID_RE = re.compile(r"^T[1-9]\d*$")   # T1, T2, … T123456: no leading zeros


def front_matter(qmd: Path) -> dict:
    text = qmd.read_text(encoding="utf-8")
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n", text, re.S)
    return yaml.safe_load(m.group(1)) if m else {}


def _name(n) -> str:
    """An author name may be a string, {literal: ...}, or {given: ..., family: ...}."""
    if isinstance(n, dict):
        return n.get("literal") or " ".join(x for x in (n.get("given"), n.get("family")) if x)
    return str(n)


def author_names(meta: dict) -> str:
    a = meta.get("author", "")
    if not isinstance(a, list):
        a = [a]
    return "; ".join(_name(x.get("name", "")) if isinstance(x, dict) else str(x) for x in a)


def load_articles() -> dict[str, dict]:
    out = {}
    for qmd in sorted(ARTICLES.glob("T*/index.qmd")):
        meta = front_matter(qmd)
        meta["_dir"] = qmd.parent.name
        out[str(meta.get("article-id", ""))] = meta
    return out


def load_editions() -> list[dict]:
    eds = []
    for f in EDITIONS.glob("edition-*.json"):
        n = int(re.search(r"edition-(\d+)\.json$", f.name).group(1))
        data = json.loads(f.read_text(encoding="utf-8"))
        data["_n"] = n
        data["_file"] = f.name
        eds.append(data)
    return sorted(eds, key=lambda d: d["_n"])


def check() -> int:
    errors, warnings = [], []
    arts = load_articles()
    for qmd in sorted(ARTICLES.glob("T*/index.qmd")):
        meta = front_matter(qmd)
        aid = str(meta.get("article-id", ""))
        if not ID_RE.match(aid):
            errors.append(f"{qmd}: article-id '{aid}' must look like T1 (no leading zeros)")
        elif aid != qmd.parent.name:
            errors.append(f"{qmd}: article-id {aid} does not match folder {qmd.parent.name}")
        elif meta.get("article-number") != int(aid[1:]):
            errors.append(f"{qmd}: article-number should be {int(aid[1:])} (used for numeric sorting)")
        url = (meta.get("citation") or {}).get("url")
        if url != f"{BASE_URL}/a/{aid}/":
            errors.append(f"{qmd}: citation.url should be {BASE_URL}/a/{aid}/")
    for ed in load_editions():
        if ed.get("edition") not in (None, ed["_n"]):
            errors.append(f"{ed['_file']}: 'edition' field {ed.get('edition')} != file number {ed['_n']}")
        seen = set()
        for aid in ed.get("articles", []):
            if aid in seen:
                errors.append(f"{ed['_file']}: {aid} listed twice")
            seen.add(aid)
            if aid not in arts:
                errors.append(f"{ed['_file']}: unknown article {aid}")
            elif arts[aid].get("status", "published") != "published":
                warnings.append(f"{ed['_file']}: {aid} is still '{arts[aid]['status']}'")
    for w in warnings:
        print("warning:", w)
    for e in errors:
        print("error:", e)
    print(f"{len(arts)} articles, {len(load_editions())} editions, {len(errors)} errors")
    return 1 if errors else 0


def gen() -> int:
    arts = load_articles()
    for ed in load_editions():
        n = ed["_n"]
        out_dir = EDITION_PAGES / str(n)
        out_dir.mkdir(parents=True, exist_ok=True)
        title = ed.get("title", f"Edition {n}")
        fm = {
            "title": title,
            "date": str(ed.get("date", "")),
            "edition": n,
            "description": ed.get("intro", ""),
            "edited-by": ed.get("editor", ""),
            "article-count": len(ed["articles"]),
            "toc": False,
            "format": {
                "html": {"format-links": False, **({"include-in-header": {"text": '<meta name="robots" content="noindex">'}}
                         if any(arts[x].get("status", "published") != "published" for x in ed["articles"]) else {})},
                "typst": {
                    "papersize": "us-letter",
                    "margin": {"x": "0.85in", "y": "0.8in"},
                    "fontsize": "11pt",
                    "include-in-header": [
                        {"text": (
                            "#set page(footer: context [#set text(size: 7.5pt, fill: luma(90))\n"
                            f"t.N3PAY.net · Edition {n} · #link(\"{BASE_URL}/e/{n}/\")[t.n3pay.net/e/{n}/]"
                            " #h(1fr) Each article keeps its own ID and page numbers])\n"
                        )},
                    ],
                },
            },
        }
        html_rows, pdf_rows = [], []
        for aid in ed["articles"]:
            m = arts[aid]
            t = str(m.get("title", aid)).replace("|", "\\|")
            desc = str(m.get("subtitle") or m.get("description") or "").strip().replace("|", "\\|")
            who = author_names(m)
            html_rows.append(f"| [{aid}](../../a/{aid}/index.qmd) | **[{t}](../../a/{aid}/index.qmd)**<br>{desc} | {who} |")
            pdf_rows.append(f"**{aid}** · **{t}**  \n{desc}  \n*{who}* · <{BASE_URL}/a/{aid}/>\n")
        head = "| ID | Article | Author |\n|----|---------|--------|"
        body = f"""<!-- GENERATED from editions/{ed['_file']} by tools/editions.py — do not edit; edit the JSON. -->

::: {{.content-visible when-format="html"}}
[Download the whole edition (PDF)](t-n3pay-edition-{n}.pdf){{.btn .btn-primary}}
[Edition JSON](../../editions/{ed['_file']}){{.btn .btn-outline-secondary}}

::: {{.edition-toc}}
{head}
{chr(10).join(html_rows)}
:::
:::

::: {{.content-visible unless-format="html"}}
{ed.get('intro', '')}

**In this edition** · edited by {ed.get('editor', '')} · {BASE_URL}/e/{n}/

{chr(10).join(pdf_rows)}

Every article has a permanent ID. To find one again, go to `t.n3pay.net/a/<ID>/`.
:::
"""
        (out_dir / "index.qmd").write_text(
            "---\n" + yaml.safe_dump(fm, sort_keys=False, allow_unicode=True) + "---\n\n" + body,
            encoding="utf-8",
        )
        print(f"wrote {out_dir.relative_to(ROOT)}/index.qmd ({len(ed['articles'])} articles)")
    gen_downloads(arts)
    return 0


def gen_downloads(arts: dict[str, dict]) -> None:
    """downloads.qmd: every edition PDF and every article PDF on one page, newest first."""
    def cell(x) -> str:
        return str(x).replace("|", "\\|").strip()

    ed_rows = []
    for ed in reversed(load_editions()):
        n = ed["_n"]
        ids = ", ".join(f"[{a}](a/{a}/index.qmd)" for a in ed["articles"])
        ed_rows.append(
            f"| **{n}** | [{cell(ed.get('title', f'Edition {n}'))}](e/{n}/index.qmd) | {ed.get('date', '')} "
            f"| {ids} | [PDF](e/{n}/t-n3pay-edition-{n}.pdf){{.pdf-link}} |"
        )
    art_rows = []
    for aid, m in sorted(arts.items(), key=lambda kv: -int(kv[0][1:])):
        status = m.get("status", "published")
        flag = "" if status == "published" else f" [{status}]{{.status-draft}}"
        art_rows.append(
            f"| **{aid}** | [{cell(m.get('title', aid))}](a/{aid}/index.qmd){flag} | {cell(author_names(m))} "
            f"| {m.get('date', '')} | [PDF](a/{aid}/index.pdf){{.pdf-link}} |"
        )
    page = f"""---
title: "Downloads"
subtitle: "Every edition and every article as a print-ready PDF"
toc: false
---

<!-- GENERATED by tools/editions.py gen from editions/*.json and a/*/index.qmd. Do not edit. -->

Each PDF is letter-sized. Every page footer shows the article ID and its permalink, so a printed page
can always be traced back to its article.

## Editions

An edition PDF has a contents page followed by each of its articles, with bookmarks.

::: {{.downloads-table}}
| # | Edition | Date | Articles | Download |
|--:|---------|------|----------|----------|
{chr(10).join(ed_rows) if ed_rows else "| | *No editions yet* | | | |"}
:::

## Articles

::: {{.downloads-table}}
| ID | Article | Author | Date | Download |
|----|---------|--------|------|----------|
{chr(10).join(art_rows) if art_rows else "| | *No articles yet* | | | |"}
:::
"""
    (ROOT / "downloads.qmd").write_text(page, encoding="utf-8")
    print(f"wrote downloads.qmd ({len(ed_rows)} editions, {len(art_rows)} articles)")


def pdf() -> int:
    from pypdf import PdfWriter, PdfReader

    arts = load_articles()
    rc = 0
    for ed in load_editions():
        n = ed["_n"]
        cover = SITE / "e" / str(n) / "index.pdf"
        parts = [(f"Edition {n}: contents", cover)] + [
            (f"{aid} · {arts[aid].get('title', '')}", SITE / "a" / aid / "index.pdf")
            for aid in ed["articles"]
        ]
        missing = [p for _, p in parts if not p.exists()]
        if missing:
            print(f"edition {n}: missing {', '.join(str(p) for p in missing)}; run `quarto render` first")
            rc = 1
            continue
        w = PdfWriter()
        for label, p in parts:
            start = len(w.pages)
            w.append(PdfReader(p))
            w.add_outline_item(title=label, page_number=start)
        w.add_metadata({
            "/Title": f"t.N3PAY.net {ed.get('title', f'Edition {n}')}",
            "/Author": ed.get("editor", "t.N3PAY.net"),
            "/Subject": f"{BASE_URL}/e/{n}/ · articles {', '.join(ed['articles'])}",
        })
        out = SITE / "e" / str(n) / f"t-n3pay-edition-{n}.pdf"
        with out.open("wb") as fh:
            w.write(fh)
        print(f"wrote {out.relative_to(ROOT)} ({len(w.pages)} pages)")
    return rc


REDIRECT = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>{aid} · t.N3PAY.net</title>
<link rel="canonical" href="{url}">
<meta name="robots" content="noindex">
<meta http-equiv="refresh" content="0; url=../{aid}/">
</head><body><p>Article IDs have no leading zeros. This is <a href="../{aid}/">{aid}</a>.</p></body></html>
"""


def redirects() -> int:
    """Zero-padded spellings (T01, T001, T0001) forward to the real page, so a mistyped
    citation still lands. Only up to four digits; nobody pads further than that."""
    count = 0
    for aid in load_articles():
        n = aid[1:]
        url = f"{BASE_URL}/a/{aid}/"
        for width in range(len(n) + 1, 5):
            alias = SITE / "a" / f"T{n.zfill(width)}"
            if (ARTICLES / alias.name).exists():
                continue  # never shadow a real article
            alias.mkdir(parents=True, exist_ok=True)
            (alias / "index.html").write_text(REDIRECT.format(aid=aid, url=url), encoding="utf-8")
            count += 1
    print(f"wrote {count} redirect pages for zero-padded IDs")
    cloudflare_files()
    return 0


def cloudflare_files() -> None:
    """Cloudflare Pages control files in _site/.
    _redirects: real 301s for zero-padded IDs (the HTML pages above are the fallback for other hosts).
    _headers:   X-Robots-Tag: noindex on every draft article (HTML and PDF), and on any edition
                that contains a draft, until it is set to status: published."""
    arts = load_articles()
    redirects, headers = [], []
    for aid in sorted(arts, key=lambda a: int(a[1:])):
        n = aid[1:]
        for width in range(len(n) + 1, 5):
            alias = f"T{n.zfill(width)}"
            if not (ARTICLES / alias).exists():
                redirects += [f"/a/{alias} /a/{aid}/ 301", f"/a/{alias}/* /a/{aid}/:splat 301"]
        if arts[aid].get("status", "published") != "published":
            headers += [f"/a/{aid}/*", "  X-Robots-Tag: noindex", ""]
    for ed in load_editions():
        if any(arts.get(a, {}).get("status", "published") != "published" for a in ed["articles"]):
            headers += [f"/e/{ed['_n']}/*", "  X-Robots-Tag: noindex", ""]
    (SITE / "_redirects").write_text("\n".join(redirects) + "\n", encoding="utf-8")
    (SITE / "_headers").write_text("\n".join(headers) + "\n", encoding="utf-8")
    print(f"wrote _site/_redirects ({len(redirects)} rules) and _site/_headers "
          f"({headers.count('  X-Robots-Tag: noindex')} noindex paths)")


TEMPLATE = """---
article-id: {aid}
article-number: {num}
title: "TITLE"
subtitle: "SUBTITLE"
author:
  - name:
      literal: "Claude.ai as prompted by Matt N3PAY"
    url: https://n3pay.net
date: {date}
status: draft
categories: []
description: >
  One or two sentences for listings and link previews.
citation:
  type: webpage
  container-title: "t.N3PAY.net"
  url: {base}/a/{aid}/
  id: {aid}
---

Start writing here.
"""


def new() -> int:
    # Any folder named T<digits> counts, padded or not, so a stray T0007 can't cause a reuse.
    nums = [int(p.name[1:]) for p in ARTICLES.glob("T*") if p.is_dir() and p.name[1:].isdigit()]
    num = max(nums, default=0) + 1
    aid = f"T{num}"
    d = ARTICLES / aid
    d.mkdir()
    (d / "index.qmd").write_text(
        TEMPLATE.format(aid=aid, num=num, date=dt.date.today().isoformat(), base=BASE_URL),
        encoding="utf-8",
    )
    print(f"created a/{aid}/index.qmd → {BASE_URL}/a/{aid}/")
    return 0


if __name__ == "__main__":
    cmds = {"check": check, "gen": gen, "pdf": pdf, "redirects": redirects, "new": new}
    if len(sys.argv) != 2 or sys.argv[1] not in cmds:
        print(__doc__)
        sys.exit(2)
    sys.exit(cmds[sys.argv[1]]())
