# Numeric corrections — 2026-12-03

Two rounds of external review. Round 1 caught that the spread strata didn't sum
to the calibration bucket. Round 2 caught, by arithmetic on four numbers, that
the price column was mislabelled. Both were right. **Nothing directional changed.**

## Root cause (round 1)

`09_figures.py` computed the spread bands on the **full `pre_event.csv` frame**
(all 4,586 markets, no price filter), while the write-up presented them as the
**50–60% price bucket** (n=928). Two populations, one table. The reported
`>15pt n = 505` reproduces from neither frame.

The `502` in "502 of 505 NCAAF" appears to have bled over from the 502 matched
cross-venue events — an unrelated quantity.

## Corrected — de-vigged price in (50¢, 60¢], n = 928

| spread | n | de-vigged price | actual | P&L buying at ask | t |
|---|---|---|---|---|---|
| ≤2pt | **444** | 54.8 | 58.6 | **+3.21¢** | +1.38 |
| 2–6pt | 72 | 55.0 | 50.0 | −6.89¢ | −1.17 |
| 6–15pt | 34 | 54.1 | 61.8 | +1.71¢ | +0.20 |
| **>15pt** | **378** | **53.6** | **61.4** | **−24.26¢** | **−9.52** |

Sums to 928 ✓. Weighted price 54.3¢ and weighted win rate 59.2% both reproduce
the calibration table's 50–60% row exactly — the strata now derive from the same
population as the parent bucket.

Wide-bucket book in full: **mean bid 25.0¢ · mean ask 85.6¢ · true mid 55.3¢ ·
mean spread 60.7¢ · realised 61.4%.** NCAAF **375 of 378**. Zero-volume **70.9%**
(268 of 378). Maker **+35.40¢, t = +13.40**.

## Round 2 — the price column was mislabelled

The four wide-bucket numbers overdetermine each other. Taker checks out
(61.4 − 85.6 = −24.2), but maker − taker = 59.66¢ implies a mean mid of 55.8¢,
not the 53.6¢ in the table.

**The P&L identity is exact.** maker − taker = 59.66¢ = mean spread (60.66¢)
− the 1¢ given up stepping inside the bid. No zero bids: all 378 markets had a
live bid above 1¢, the `.clip(0.01, 0.99)` never binds, no fill-rule fudge.

**The wrong number was the label.** The column is `fair_yes`, which is
**ask-normalised**, not `(bid+ask)/2`:

- `fair_yes` mean = **53.58¢**
- true mid mean = **55.31¢** — the 1.7¢ the arithmetic detected

It was introduced by relabelling the column `midpoint` during the round-1 fix.
Now reads `de-vigged price`, with the full book printed beneath it.

## For reference — same bands on all 4,586 markets

| spread | n | actual | P&L at ask | t |
|---|---|---|---|---|
| ≤2pt | 2,364 | 49.5 | −0.58¢ | −0.61 |
| 2–6pt | 377 | 54.4 | +0.46¢ | +0.20 |
| 6–15pt | 356 | 47.5 | −5.76¢ | −2.49 |
| **>15pt** | **1,489** | 50.3 | **−27.22¢** | **−21.09** |

NCAAF 1,468 of 1,489 · zero-volume 72.1% · maker +27.07¢, t = +21.10.

## Old → new

| was | is |
|---|---|
| >15pt n = 505 | **378** |
| −26.64¢, t = −11.99 | **−24.26¢, t = −9.52** |
| ≤2pt n = 441, +3.12¢, t = 1.34 | **444, +3.21¢, t = 1.38** |
| 2–6pt −5.44¢ · 6–15pt +2.38¢ | **−6.89¢ · +1.71¢** |
| mean ask 87¢ / 60% actual | **85.6¢ / 61.4%** |
| NCAAF "502 of 505" / "502 of 531" | **375 of 378** |
| maker +27¢ | **+35.40¢** on the band (+27.07¢ all-markets) |
| "72% never traded" | **70.9%** on the band (72.1% all wide) |
| **"1,489 of 4,586 never traded — nearly a third"** | **1,199 of 4,586 = 26.1%.** 1,489 is the count of *wide-spread* markets. |
| price column labelled `midpoint` | **`de-vigged price`** — ask-normalised, 1.7¢ below the true mid |

## Figures regenerated

Prose was fixed in round 1; the PNGs were not, leaving charts that contradicted
the table above them. All four regenerated:

- **`02_taker_vs_maker.png`**, **`03_volume_vs_spread.png`** — now computed on the
  928-market band, with the frame in the caption. Fig 3's headline was a
  hardcoded `'72%'`; it's computed now.
- **`04_cross_venue.png`** — was reading `xvenue.csv` (27,999 obs / 477 events,
  pre-UFC) while the README quoted 28,519 / 527. Now reads `xvenue_all.csv`.
  Neither review caught this one.
- **Two assertions added to `09_figures.py`:** `len(BAND)==928`, and the strata
  must sum to the parent bucket.

## Verified unchanged

Calibration n=4,586, Brier 0.2133, 50–60% bucket n=928 at +4.86 pts — reproduces
exactly from `pre_event.csv`. Cross-venue 28,519 obs / 527 events / median gap
0.50¢ / median executable −1.00¢ / 6.21% positive / 1.27% above 2¢.

Event counts: **565** matched (502 team + 63 UFC), **527** cycle-aligned. 13 UFC
fights matched but produced no aligned observations. UFC is thin but not a filter
bug: 520 obs / 50 events = **10.4 per fight** against NHL 61.8, NFL 62.4, NBA 39.7.

## Three checks, now locked

1. **Every stratified table prints its filter** — in the table and in figure captions.
2. **The strata must sum to the parent bucket** before any number is quoted. One
   `assert`, now in the script.
3. **When reported numbers overdetermine each other, check they reconcile.**
   Taker, maker, bid, ask and spread form an identity. The identity held; the
   label didn't. Arithmetic on your own summary table is free and finds things a
   re-run never will.

---

# Round 3 — reproducibility, and one more self-contradiction

## The repo claimed something it couldn't do

`.gitignore` excluded every `.csv` but the two 2,000-row samples, while the
Layout section said *"numbered 01–10, run in order; 09 regenerates every
figure."* A reviewer who cloned and followed that instruction got
`FileNotFoundError`: `09_figures.py` reads `pre_event.csv` and `xvenue_all.csv`,
neither committed. The `assert len(BAND)==928` guaranteed nothing else could ever
satisfy it either.

**Fixed, and verified by actually doing it.** Both derived files are now
committed — `pre_event.csv` (4,586 rows, 1.2MB) and `xvenue_all.csv` (28,519
rows, 5.0MB), trivial for GitHub. A fresh checkout was built containing exactly
what git would track, `python analysis/09_figures.py` was run inside it, and all
four PNGs regenerated. The committed PNGs are byte-identical to the
clone-regenerated ones — **no script/figure drift**. `NOTES_FOR_ME.md` confirmed
absent from the tracked set.

`09_figures.py` also wrote to `repo/figures/`, a path that doesn't exist in a
clone. Now `figures/`.

New README section, **Reproducing the figures**: which two files are committed,
the one command, the full chain, and the honest limit — the method reproduces,
the dataset cannot, because the capture is live-only and the 2026-09-18 to
2026-11-21 window is gone for everyone including me.

## Finding 2 contradicted the repo's own title

The prose said *"the 'price' in that calculation was a midpoint — the middle of
the gap between buyers and sellers."* The footnote four lines below said it was
ask-normalised and 1.7¢ off the true mid. Both can't be true, and the repo is
titled *The midpoint artifact*.

Rewritten: the price is a **mid-book summary number** — mine de-vigged and
ask-normalised, most published work's the raw midpoint — and in the wide bucket
the book was bid 25¢ / ask 85.6¢, with the summary at 53.6¢ and the true mid at
55.3¢, **neither tradeable**. The robustness check that answers the obvious
objection (true mid moves Brier 0.2133 → 0.2127, bulge unchanged) was parked in
a later section and is now stated where the claim is made.

The artifact was never about picking the wrong mid. It's about quoting any mid
in a book nobody trades in. The title stands.

## The log-axis floor is now labelled

`max(d.vol.median(), 0.1)` floors the wide bucket at 0.1 so a log axis can draw
it. The true median is **zero**, and an unlabelled substituted value is the wrong
detail to leave in a project arguing that plotted numbers can describe things
that don't exist. Every bar in fig 3's left panel is now annotated with its real
median, and the wide bucket reads **"median = 0 (log axis floor)"** in red.

## `assert len(BAND)==928` demoted to a warning

Correctly identified as a tripwire, not a check — it fires on any new data. The
snapshot check now prints a warning naming the drift. The **sum-check stays a
hard assert**, because *strata must sum to the parent bucket* is a real
invariant and holds on any dataset.

## Fourth locked check

4. **The repo must run from a clone.** Build a checkout with exactly what git
   tracks, run the command the README documents, and confirm the regenerated
   artifacts match the committed ones. A README that documents a command nobody
   can run is worse than one that documents nothing.
