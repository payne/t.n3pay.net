#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml>=6", "pypdf>=5"]
# ///
"""Edition tooling for t.N3PAY.net and t.OJUG.org.

  check  validate article IDs and editions/edition-*.json
  gen    write e/<N>/index.qmd for every edition (run before `quarto render`)
  pdf    merge the rendered cover and article PDFs into <output-dir>/e/<N>/<slug>-edition-<N>.pdf
  redirects  write _site/a/T01/, T001/, T0001/ … pages that redirect to the real /a/T1/,
             remove rough drafts and held-back editions from the output, and write _headers
  new    allocate the next article ID and create a/<ID>/index.qmd
  publish [YYYY-MM-DD]  set status: published on every draft that is due (see publish_date);
         the date defaults to today in Omaha. Run daily by .github/workflows/publish.yml.

editions/edition-<N>.json is the single source of truth for what is in an edition.

The site (name, address, output folder) comes from the Quarto profile named by
$QUARTO_PROFILE, read from _quarto-<profile>.yml. The default is profile.default in _quarto.yml.
"""
from __future__ import annotations

import calendar
import datetime as dt
import json
import os
import re
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml

ROOT = Path(__file__).resolve().parent.parent
ARTICLES = ROOT / "a"
EDITIONS = ROOT / "editions"
EDITION_PAGES = ROOT / "e"


def load_profile() -> tuple[str, dict, Path]:
    base = yaml.safe_load((ROOT / "_quarto.yml").read_text(encoding="utf-8"))
    name = os.environ.get("QUARTO_PROFILE") or base.get("profile", {}).get("default")
    if not name or "," in name:
        sys.exit(f"QUARTO_PROFILE must name one site profile (got {name!r})")
    f = ROOT / f"_quarto-{name}.yml"
    if not f.exists():
        sys.exit(f"no {f.name}: unknown site profile {name!r}")
    prof = yaml.safe_load(f.read_text(encoding="utf-8"))
    out = (prof.get("project") or {}).get("output-dir") or base["project"].get("output-dir", "_site")
    return name, prof["pub"], ROOT / out


PROFILE, PUB, SITE = load_profile()
BASE_URL = PUB["url"]          # https://t.n3pay.net
NAME = PUB["name"]             # t.N3PAY.net
HOST = PUB["host"]             # t.n3pay.net
SLUG = PUB["slug"]             # t-n3pay  (edition PDF names)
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


STATUSES = ("rough-draft", "draft", "published")


def is_rough(meta: dict) -> bool:
    """Rough drafts are not deployed. Quarto skips them because they also set draft: true."""
    return meta.get("status") == "rough-draft"


def held(ed: dict, arts: dict[str, dict]) -> bool:
    """An edition is held back (not deployed) while any of its articles is a rough draft."""
    return any(is_rough(arts.get(a, {})) for a in ed["articles"])


TZ = "America/Chicago"   # "the last day of the month" means in Omaha


def month_end(d: dt.date) -> dt.date:
    return d.replace(day=calendar.monthrange(d.year, d.month)[1])


def publish_date(notified: dt.date) -> dt.date:
    """Notice-and-objection policy (About page): the notice period is the number of days left in
    the month minus one, and publication is on the last day of the month. If that period would
    be zero or less (FYI sent on either of the last two days), it waits until the next month's end."""
    end = month_end(notified)
    if (end - notified).days - 1 >= 1:
        return end
    return month_end(end + dt.timedelta(days=1))


def has_todo(aid: str) -> bool:
    return "TODO" in (ARTICLES / aid / "index.qmd").read_text(encoding="utf-8")


def check() -> int:
    errors, warnings = [], []
    arts = load_articles()
    today = dt.datetime.now(ZoneInfo(TZ)).date()
    for aid, meta in arts.items():
        status = meta.get("status", "published")
        if status not in STATUSES:
            errors.append(f"{aid}: status '{status}' must be one of {', '.join(STATUSES)}")
        if (status == "rough-draft") != (meta.get("draft") is True):
            errors.append(f"{aid}: set 'draft: true' exactly when status is rough-draft "
                          f"(status is '{status}', draft is {meta.get('draft')!r})")
        notified, hold = meta.get("notified"), meta.get("hold", False)
        if "notified" in meta and (not isinstance(notified, dt.date) or isinstance(notified, dt.datetime)):
            errors.append(f"{aid}: notified must be a date like 2026-12-19 (got {notified!r})")
            notified = None
        if not isinstance(hold, bool):
            errors.append(f"{aid}: hold must be true or false (got {hold!r})")
        if status == "rough-draft" and notified:
            errors.append(f"{aid}: a rough draft can't have 'notified'; set status: draft first")
        if status == "draft":
            if not notified:
                warnings.append(f"{aid}: draft has no 'notified' date, so it won't be published automatically")
            elif hold is True:
                warnings.append(f"{aid}: on hold; it won't be published until 'hold' is removed")
            else:
                when = publish_date(notified)
                todo = " (but it still has a TODO, which blocks it)" if has_todo(aid) else ""
                warnings.append(f"{aid}: will be published on {when}{todo}" if when > today
                                else f"{aid}: was due on {when}; run `make publish`{todo}")
    for qmd in sorted(ARTICLES.glob("T*/index.qmd")):
        meta = front_matter(qmd)
        aid = str(meta.get("article-id", ""))
        if not ID_RE.match(aid):
            errors.append(f"{qmd}: article-id '{aid}' must look like T1 (no leading zeros)")
        elif aid != qmd.parent.name:
            errors.append(f"{qmd}: article-id {aid} does not match folder {qmd.parent.name}")
        elif meta.get("article-number") != int(aid[1:]):
            errors.append(f"{qmd}: article-number should be {int(aid[1:])} (used for numeric sorting)")
        cit = meta.get("citation") or {}
        for key in ("url", "container-title"):
            if key in cit:
                errors.append(f"{qmd}: remove citation.{key}; it comes from the site profile (_quarto-<site>.yml)")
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
        if held(ed, arts):
            warnings.append(f"{ed['_file']}: held back (not deployed) while it contains a rough draft")
    for w in warnings:
        print("warning:", w)
    for e in errors:
        print("error:", e)
    print(f"{len(arts)} articles, {len(load_editions())} editions, {len(errors)} errors")
    return 1 if errors else 0


# Callsigns: one or two letters, a digit, then one to four letters (KX0U, W0PYA, KF0ZGK, W1AW).
# A slashed zero (Ø) counts as 0. Tokens of that shape that aren't callsigns go in NOT_CALLSIGNS.
CALLSIGN_RE = re.compile(r"(?<![A-Za-z0-9])[A-Z]{1,2}[0-9][A-Z]{1,4}(?![A-Za-z0-9])")
NOT_CALLSIGNS = {
    "A1A", "A2A", "A3E", "F1B", "F1D", "F2A", "F3E", "G3E", "J2A", "J2B", "J3E",  # emission designators
    "C4FM", "P2P", "RT3S",  # a digital mode, peer-to-peer, a radio model
}


def callsigns_in(aid: str) -> set[str]:
    """Callsigns in an article's title, subtitle, description and body (not its author line)."""
    text = (ARTICLES / aid / "index.qmd").read_text(encoding="utf-8")
    meta = front_matter(ARTICLES / aid / "index.qmd")
    body = re.sub(r"^---\s*\n.*?\n---\s*\n", "", text, count=1, flags=re.S)
    body = re.sub(r"<!--.*?-->", "", body, flags=re.S)
    text = "\n".join([str(meta.get(k) or "") for k in ("title", "subtitle", "description")] + [body])
    return {c for c in CALLSIGN_RE.findall(text.replace("Ø", "0")) if c not in NOT_CALLSIGNS}


def gen_callsigns(arts: dict[str, dict]) -> None:
    """e/_callsigns.md: for every edition (newest first), its callsigns A–Z, each linked to QRZ.
    editions.qmd includes it."""
    out = []
    for ed in reversed(load_editions()):
        if held(ed, arts):
            continue
        where: dict[str, list[str]] = {}
        for aid in ed["articles"]:
            for c in callsigns_in(aid):
                where.setdefault(c, []).append(aid)
        links = [f'[{c}](https://www.qrz.com/db/{c} "In {", ".join(where[c])}")' for c in sorted(where)]
        title = ed.get("title", f"Edition {ed['_n']}")
        out.append(f"### [{title}](e/{ed['_n']}/index.qmd) {{.unlisted}}\n\n"
                   + (f"::: {{.callsign-list}}\n{chr(10).join(f'- {x}' for x in links)}\n:::\n" if links
                      else "No callsigns.\n"))
    page = ("<!-- GENERATED from editions/*.json and the articles by tools/editions.py — do not edit. -->\n\n"
            + "\n".join(out))
    (EDITION_PAGES / "_callsigns.md").write_text(page, encoding="utf-8")
    print(f"wrote e/_callsigns.md ({len(out)} editions)")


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
            **({"draft": True} if held(ed, arts) else {}),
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
                            f"{NAME} · Edition {n} · #link(\"{BASE_URL}/e/{n}/\")[{HOST}/e/{n}/]"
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
[Download the whole edition (PDF)]({SLUG}-edition-{n}.pdf){{.btn .btn-primary}}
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

Every article has a permanent ID. To find one again, go to `{HOST}/a/<ID>/`.
:::
"""
        (out_dir / "index.qmd").write_text(
            "---\n" + yaml.safe_dump(fm, sort_keys=False, allow_unicode=True) + "---\n\n" + body,
            encoding="utf-8",
        )
        print(f"wrote {out_dir.relative_to(ROOT)}/index.qmd ({len(ed['articles'])} articles)")
    gen_downloads(arts)
    gen_callsigns(arts)
    return 0


def gen_downloads(arts: dict[str, dict]) -> None:
    """downloads.qmd: every edition PDF and every article PDF on one page, newest first."""
    def cell(x) -> str:
        return str(x).replace("|", "\\|").strip()

    ed_rows = []
    for ed in reversed(load_editions()):
        if held(ed, arts):
            continue
        n = ed["_n"]
        ids = ", ".join(f"[{a}](a/{a}/index.qmd)" for a in ed["articles"])
        ed_rows.append(
            f"| **{n}** | [{cell(ed.get('title', f'Edition {n}'))}](e/{n}/index.qmd) | {ed.get('date', '')} "
            f"| {ids} | [PDF](e/{n}/{SLUG}-edition-{n}.pdf){{.pdf-link}} |"
        )
    art_rows = []
    for aid, m in sorted(arts.items(), key=lambda kv: -int(kv[0][1:])):
        if is_rough(m):
            continue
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
        if held(ed, arts):
            print(f"edition {n}: held back (contains a rough draft); no PDF")
            continue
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
            "/Title": f"{NAME} {ed.get('title', f'Edition {n}')}",
            "/Author": ed.get("editor", NAME),
            "/Subject": f"{BASE_URL}/e/{n}/ · articles {', '.join(ed['articles'])}",
        })
        out = SITE / "e" / str(n) / f"{SLUG}-edition-{n}.pdf"
        with out.open("wb") as fh:
            w.write(fh)
        print(f"wrote {out.relative_to(ROOT)} ({len(w.pages)} pages)")
    return rc


REDIRECT = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>{aid} · {name}</title>
<link rel="canonical" href="{url}">
<meta name="robots" content="noindex">
<meta http-equiv="refresh" content="0; url=../{aid}/">
</head><body><p>Article IDs have no leading zeros. This is <a href="../{aid}/">{aid}</a>.</p></body></html>
"""


def redirects() -> int:
    """Zero-padded spellings (T01, T001, T0001) forward to the real page, so a mistyped
    citation still lands. Only up to four digits; nobody pads further than that."""
    count = 0
    for aid, meta in load_articles().items():
        if is_rough(meta):
            continue
        n = aid[1:]
        url = f"{BASE_URL}/a/{aid}/"
        for width in range(len(n) + 1, 5):
            alias = SITE / "a" / f"T{n.zfill(width)}"
            if (ARTICLES / alias.name).exists():
                continue  # never shadow a real article
            alias.mkdir(parents=True, exist_ok=True)
            (alias / "index.html").write_text(REDIRECT.format(aid=aid, url=url, name=NAME), encoding="utf-8")
            count += 1
    print(f"wrote {count} redirect pages for zero-padded IDs")
    prune_held()
    cloudflare_files()
    return 0


def prune_held() -> None:
    """Quarto's draft-mode leaves an empty HTML stub and still renders the full PDF for a draft.
    Remove the whole output folder of every rough draft and held-back edition, so none of it
    is deployed (the URL is then a 404)."""
    import shutil

    arts = load_articles()
    gone = [SITE / "a" / aid for aid, m in arts.items() if is_rough(m)]
    gone += [SITE / "e" / str(ed["_n"]) for ed in load_editions() if held(ed, arts)]
    for d in gone:
        shutil.rmtree(d, ignore_errors=True)
    print(f"removed {len(gone)} rough-draft / held-back folders from {SITE.name}/")


def cloudflare_files() -> None:
    """Cloudflare control files in the output folder.
    _redirects: real 301s for zero-padded IDs (the HTML pages above are the fallback for other hosts).
    _headers:   X-Robots-Tag: noindex on every draft article (HTML and PDF), and on any edition
                that contains a draft, until it is set to status: published."""
    arts = load_articles()
    redirects, headers = [], []
    for aid in sorted(arts, key=lambda a: int(a[1:])):
        if is_rough(arts[aid]):
            continue
        n = aid[1:]
        for width in range(len(n) + 1, 5):
            alias = f"T{n.zfill(width)}"
            if not (ARTICLES / alias).exists():
                redirects += [f"/a/{alias} /a/{aid}/ 301", f"/a/{alias}/* /a/{aid}/:splat 301"]
        if arts[aid].get("status", "published") != "published":
            headers += [f"/a/{aid}/*", "  X-Robots-Tag: noindex", ""]
    for ed in load_editions():
        if held(ed, arts):
            continue
        if any(arts.get(a, {}).get("status", "published") != "published" for a in ed["articles"]):
            headers += [f"/e/{ed['_n']}/*", "  X-Robots-Tag: noindex", ""]
    (SITE / "_redirects").write_text("\n".join(redirects) + "\n", encoding="utf-8")
    (SITE / "_headers").write_text("\n".join(headers) + "\n", encoding="utf-8")
    print(f"wrote {SITE.name}/_redirects ({len(redirects)} rules) and {SITE.name}/_headers "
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
status: rough-draft   # rough-draft (not deployed) → draft (public, noindex) → published
draft: true           # keep exactly while status is rough-draft; `make check` enforces this
# When it becomes a draft: remove draft: true, set status: draft, send the FYI emails, then add
#   notified: YYYY-MM-DD   (date the emails went out; it is published automatically when due)
#   hold: true             (only while an objection is open)
categories: []
description: >
  One or two sentences for listings and link previews.
# citation url and container-title come from the site profile (_quarto-<site>.yml).
citation:
  type: webpage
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
        TEMPLATE.format(aid=aid, num=num, date=dt.date.today().isoformat()),
        encoding="utf-8",
    )
    print(f"created a/{aid}/index.qmd → /a/{aid}/ on every site")
    return 0


def publish(today: str | None = None) -> int:
    """Set status: published on every draft whose publish_date has come, unless it is on hold or
    still has a TODO. Changes only the status line, so the rest of the front matter is untouched."""
    day = dt.date.fromisoformat(today) if today else dt.datetime.now(ZoneInfo(TZ)).date()
    done = []
    for aid, meta in sorted(load_articles().items(), key=lambda kv: int(kv[0][1:])):
        notified = meta.get("notified")
        if meta.get("status") != "draft" or not isinstance(notified, dt.date) or meta.get("hold") is True:
            continue
        if publish_date(notified) > day:
            continue
        if has_todo(aid):
            print(f"{aid}: due, but not published because it still has a TODO")
            continue
        qmd = ARTICLES / aid / "index.qmd"
        text, n = re.subn(r"^status:[ \t]*draft[ \t]*(#.*)?$", "status: published", qmd.read_text(encoding="utf-8"),
                          count=1, flags=re.M)
        if n != 1:
            print(f"{aid}: due, but no 'status: draft' line found to change")
            continue
        qmd.write_text(text, encoding="utf-8")
        done.append(aid)
        print(f"{aid}: published (notified {notified}, due {publish_date(notified)})")
    print(f"{day}: {len(done)} article(s) published" + (f": {' '.join(done)}" if done else ""))
    return 0


if __name__ == "__main__":
    cmds = {"check": check, "gen": gen, "pdf": pdf, "redirects": redirects, "new": new, "publish": publish}
    if len(sys.argv) not in (2, 3) or sys.argv[1] not in cmds or (len(sys.argv) == 3 and sys.argv[1] != "publish"):
        print(__doc__)
        sys.exit(2)
    sys.exit(cmds[sys.argv[1]](*sys.argv[2:]))
