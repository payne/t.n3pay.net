# Edition 1 release checklist

As of 2026-12-31, 9:30 a.m. Edition 1 is T1–T10. It is released when all ten are `published`; until
then its page is live but hidden from search engines.

## Publish automatically today

Nothing to do unless someone objected. If so, add `hold: true` to that article and push before the
daily GitHub job runs (lately between about 11 a.m. and 3:30 p.m. Omaha time).

- [ ] No open objections to T1, T2, T4, T8 or T9
- [ ] After the job runs: T1, T2, T4, T8 and T9 show as published on both sites

## Finish the four blocked articles

Do each item or decide to drop it, then delete the article's TODO notes. Any `TODO` left in the file
blocks publishing. These are past their notice period, so each publishes on the next daily run.

**T3 (MeshCore)**

- [ ] Get short quotes from James W8ING, Jim KX0U and John KF0ZGK, with their OK to print them, or drop the quotes
- [ ] Add the hardware, host computer and rough location of N3PAY-BBS
- [ ] Remove both TODO notes

**T5 (Winlink / RMS Radar)**

- [ ] Confirm who runs RMS Radar
- [ ] Try VARA to Mercury on the air; report the client and settings that worked
- [ ] Check the Hybrid Network details against the winlink.org pages
- [ ] Confirm the people named have had their chance to review
- [ ] Remove both TODO notes (top of the article and the Mercury section)

**T6 (DipStick)**

- [ ] Add reader reports and photos, or publish without them
- [ ] Remove the TODO note

**T7 (ICYMI)**

- [ ] Ask Bruce K6BP to review the Hams.com item
- [ ] Confirm the Extra class course is free to read
- [ ] Check the OpenRTX item and its list of supported radios in a browser
- [ ] Add any last December items
- [ ] Remove the TODO note

## T10 (Zero Retries reprint)

- [ ] Read it through at `/a/T10/`
- [x] Set to `published` (N3PAY's OK, 2026-12-31); goes live with the next deploy
- [ ] Optional courtesy: tell Steve Stroh N8GNJ about the reprint (editor@zeroretries.net)

## Release

- [x] Commit and push T10 and the edition 1 change
- [ ] Change the edition date and "December 2026" title in `editions/edition-1.json` if it slips into January
- [ ] `make check` shows 0 errors and no edition 1 article still `draft`
- [ ] `make deploy-all` (t.ojug.org is behind: T9 is still a 404 there)
- [ ] Look over `/e/1/` and the edition PDF on t.n3pay.net and t.ojug.org
- [ ] Announce it
