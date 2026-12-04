# The midpoint artifact: what order-book data does to prediction-market calibration

**A confident, statistically convincing mispricing in Kalshi's sports markets —
built, then killed, with order-book data that isn't for sale.**

Contracts priced near 54¢ won 59% of the time, across hundreds of markets. It
survived a reliability curve, a Brier score and a league-by-league breakdown. It
died to a spread test and a volume check: the "price" was a **midpoint nobody
could trade at**, and buying at the real ask loses 24¢ a contract.

This is built on 65 consecutive days of order-book data I captured myself from
both exchanges — the best bid, the best ask, and how many contracts were
available at each, recorded every hour across six leagues. Neither exchange
publishes historical order-book data, so this dataset can't be bought or
reconstructed after the fact. It exists because the collector ran for 65
consecutive days with no gaps, died on day 65 to an out-of-memory kill, and was
diagnosed from a three-second gap in a log file.

---

## What the numbers mean, up front

Prediction markets trade contracts that pay $1 if something happens and $0 if it
doesn't. So a contract trading at 60¢ is the market saying *"this is 60% likely."*
That makes every price a testable forecast — and once you know what actually
happened, you can grade it.

Two terms used throughout:

- **Spread** — the gap between the best price you can sell at and the best price
  you can buy at. It's the toll for trading. A 1¢ spread is cheap; a 40¢ spread
  means the market is effectively untradeable.
- **Brier score** — the standard way to grade a set of probability forecasts.
  Lower is better. A perfect forecaster scores 0. Always guessing 50/50 scores
  0.25. It's the average of (price − outcome)², where outcome is 1 or 0.

---

## Finding 1 — Kalshi's sports prices are broadly accurate

Group every market by its price, then check how often those things actually
happened. If the market is honest, things priced at 70¢ should happen about 70%
of the time.

![reliability curve](figures/01_reliability_curve.png)

They do, roughly. Across 4,586 settled markets the **Brier score is 0.2133**,
against 0.25 for a coin flip — real forecasting skill, but modest, which is what
you'd expect for sports.

## Finding 2 — the mispricing that looks real isn't

Look closely at the curve and there's a bulge: contracts priced near 54¢ won
**59%** of the time. Five cents of apparent free money, on nearly a thousand
markets.

It isn't real, and the reason is the thing most analyses miss. **The "price" in
that calculation was a mid-book summary number, not a price anyone could trade
at.** Mine is a de-vigged, ask-normalised estimate; most published work uses the
raw midpoint, the middle of the gap between buyers and sellers. Either way it's
a number invented from the two ends of the book.

In a healthy market that's harmless, because the gap is a cent wide and every
version of "the price" lands in the same place. In a dead market it isn't. In
this bucket's wide-spread markets the book averaged **bid 25¢, ask 85.6¢** — my
summary said **53.6¢**, the raw midpoint said **55.3¢**, and **neither was
tradeable.** You'd have paid 85.6.

Which summary you pick barely matters, and I checked: recomputing the whole
calibration on the true midpoint moved the Brier score from 0.2133 to 0.2127 and
left the bulge exactly where it was. The artifact isn't about choosing the wrong
mid. It's about quoting any mid in a book nobody trades in.

So I split the markets by how wide that gap was, and recalculated using the
price you'd actually pay:

All 928 markets whose de-vigged price sat in (50¢, 60¢], split by spread:

| spread | markets | de-vigged price | actually won | **profit buying at the real ask** | t |
|---|---|---|---|---|---|
| ≤2¢ — healthy | 444 | 54.8¢ | 58.6% | **+3.21¢** | +1.38 — not significant |
| 2–6¢ | 72 | 55.0¢ | 50.0% | −6.89¢ | −1.17 — noise |
| 6–15¢ | 34 | 54.1¢ | 61.8% | +1.71¢ | +0.20 — noise |
| **>15¢ — dead** | **378** | **53.6¢** | **61.4%** | **−24.26¢** | **−9.52** |

*The price column is the de-vigged price the bucketing is done on, **not** the raw
midpoint — it's ask-normalised and sits about 1.7¢ below `(bid+ask)/2`. For the
bottom row the actual book is: **mean bid 25.0¢, mean ask 85.6¢, true mid 55.3¢,
mean spread 60.7¢.** Every one of those 378 markets had a live bid above 1¢; none
was a one-sided book.*

The bottom row is the whole story. Those markets had an **average asking price of
85.6¢ for things that happened 61.4% of the time.** They look like an 8-point
mispricing and they lose you 24.3¢ a contract.

And college football — which produced the entire apparent effect in the first
pass, at a level that looked statistically convincing — turned out to be **375 of
those 378 dead markets.** The effect doesn't exist.

## Finding 3 — the other side of the trade, and why it's also a mirage

Every trade has two sides. If crossing the spread loses money, does *providing*
it make money? Someone posting an order and waiting earns the spread instead of
paying it.

![taker vs maker](figures/02_taker_vs_maker.png)

Maker P&L here assumes you rest a bid **one cent above the best bid** and get
filled at that price. In the dead markets that calculation says **+35¢ a
contract** (+27¢ across all 4,586 markets, not just this price band) — a number
large enough to distrust on sight. It's just the spread: maker minus taker is
59.66¢, which is the 60.66¢ mean spread less the penny you give up stepping
inside. So I checked whether anyone would actually have traded with you:

![volume vs spread](figures/03_volume_vs_spread.png)

*The wide bucket's bar in the left panel sits at 0.1, not because the median is
0.1 but because it is **zero** and a log axis cannot draw zero. The bar is
annotated accordingly.*

**70.9% of those markets never had a single trade** (72.1% across all wide-spread
markets). Median volume: zero. The books are wide *because nobody is there*,
which means your order sits unfilled forever. The +35¢ was profit on trades that
could never happen.

> **In this sample, edge and liquidity do not overlap.** Where there's trading
> volume, neither buying nor selling earns anything beyond noise. Where there's
> an apparent edge, there's nobody to trade with. One asset class over 65 days —
> stated as what was measured, not as a law of the market.

## Finding 4 — the two exchanges agree, and the difference isn't tradeable

This is the original question. For every game listed on both venues at the same
moment, how far apart are the prices, and is the gap bigger than the cost of
capturing it?

![cross venue](figures/04_cross_venue.png)

Across **28,519 simultaneously-captured observations on 527 events** — NHL, NFL,
NBA and UFC. (565 events matched across both venues; 527 of those produced
quotes aligned in the same capture cycle, the rest being mostly UFC fights
Polymarket listed too late to overlap.)

- The two venues disagree by a **median of 0.50¢**
- Both quote a **median 1¢ spread**; Polymarket's are slightly tighter on average
  (1.28¢ vs 1.80¢)
- Trading the gap means crossing both books, costing about **2¢**
- Net result: **median −1.0¢ per contract.** Only **1.27%** of observations show a
  gap above 2¢, and that's before fees

The disagreement is a quarter of the cost of acting on it. By league, UFC is the
loosest market — median gap 0.99¢ and 11.2% of observations positive, against
6.2% overall — but that rests on 520 observations across 50 fights, **10.4 per
fight against 62 for NHL and NFL**, because Polymarket lists fights late. It's
suggestive, not conclusive.

### This matches independent work

A Northwestern undergraduate study ([Ryan & Kuyper, Summer 2026](https://github.com/dylanmryan/calibrating-the-crowd)) compared Kalshi,
Polymarket and an equally weighted eleven-book sportsbook consensus across 5,333
games in six leagues, and reported Brier scores of 0.2196 / 0.2198 / 0.2196 —
every pairwise difference inside ±0.001 on a date-clustered interval. The result
held with Pinnacle as the benchmark. Their minute-level panel found lagged
predictability in both directions and no consistent directional leader.

Different venues, different sample, independently collected, same conclusion:
**closing prices on these markets are equivalent to within noise, and no blend of
them yields an edge.** Convergent nulls are worth more than single ones.

---

## Why this is worth writing down

**1,199 of 4,586 markets — just over a quarter — never traded at all**, and
1,073 of the 1,489 wide-spread markets never did. Published
work on prediction market accuracy almost always measures calibration across
every listed market, using midpoints, without order-book data. A quarter of that
sample is prices nobody ever transacted at.

This study's own first pass produced exactly that error. The college football
result survived a reliability curve, a Brier score, and a league-by-league
breakdown. It died to a spread test and a volume check. That's the difference
the order book makes, and it's the reason the data was worth collecting.

---

## The data

65 consecutive days, **no gaps**, 2026-09-18 to 2026-11-21.

| | |
|---|---|
| price observations | 635,293 — 525,858 Kalshi, 109,434 Polymarket |
| settled outcomes | 24,804 |
| successfully matched to an outcome | 521,928 rows, **99.3%** |
| leagues captured | MLB, NFL, NCAAF, NBA, NHL, UFC |
| events matched across both venues | 565 — 305 NHL, 127 NFL, 70 NBA, 63 UFC |

### Three problems the data made me solve

**The answer key was 86% incomplete.** My outcomes collector asked for one page
of results and stopped, and only queried the live endpoint. Kalshi moves settled
markets onto a separate historical endpoint once they age past a cutoff — so for
four of six leagues the live endpoint returned **zero** new results while the
archive held thousands. Fixing the paging and querying both endpoints took the
outcome set from 3,387 to **24,804**.

**Kalshi has no bookmaker's margin to strip out.** I'd assumed there was one. The
NO side of every market is mechanically `1 − YES` (verified: the largest
discrepancy across the whole dataset is 1.1e-16, i.e. floating-point dust), so
there's only one order book viewed from two directions. The column I'd labelled
`overround` was measuring the bid–ask spread. I also tested whether Finding 2
was an artifact of how I'd computed fair value — it wasn't; switching to the true
midpoint moved the Brier score from 0.2133 to 0.2127 and left the pattern intact.

**The two exchanges structure markets differently.** Kalshi lists two contracts
per game, one per team. Polymarket lists one, and which team it refers to isn't
stated — it's implied by the URL. For team sports I resolved it as a fixed rule
(Polymarket's yes side is the first team in the slug) and validated it: median
error 0.0099 under that rule against 0.1814 under the reverse, an 18× separation.
For UFC the slug abbreviations don't align at all, so those 63 fights were matched
on fighter surnames parsed out of the event titles. **Orientation was deliberately
not chosen per-event by picking whichever assignment minimised the gap** — doing
that would have biased every measured gap toward zero and quietly manufactured
the answer.

---

## Why a fair-value model can't be built on this

A natural next step is to blend both venues' prices into one fair-value
estimate and trade when a venue strays from it. The data closes that off, for a
structural reason worth stating plainly.

A fair value computed from quotes is a *transformation of those quotes*. It
inherits their quality and cannot exceed it:

- **Where the book is tight**, fair value lands within half a cent of the price
  you'd actually pay. Accurate, and redundant — it tells you what the screen
  already said.
- **Where the book is wide**, fair value is a number nobody could transact at.
  Meaningless.

There is no regime where it is both accurate and informative. And since the two
venues agree to a median 0.50¢, any blend of them sits within half a cent of
both — while trading costs two. Beating these markets requires information the
quotes don't already contain, which is a different project with different data.

## What this doesn't establish

1. **Quotes are near-simultaneous, but not millisecond-simultaneous.** The two
   collectors run back-to-back in the same cycle — the run log shows Kalshi at
   `02:26:21` and Polymarket at `02:26:24` — and 99.5% of cycles align within 60
   seconds. The matching tolerance is set to 35 minutes as a safety net for
   cycles where one leg is missing, and it almost never binds: **tightening it
   to 2 minutes drops 10 of 28,519 observations and changes no headline number**
   (median gap 0.50¢, median executable −1.00¢, 1.27% above 2¢, all identical).
   Real arbitrage still operates in milliseconds, so the 6.2% of observations
   showing a positive gap may be seconds-scale staleness — that I can't rule
   out at hourly sampling.
2. **No Polymarket depth.** The endpoint I used returns none, so the cross-venue
   result covers spread only — it answers "is there an edge at minimum size," not
   "how much could you put through it." Kalshi-side depth (median 322 contracts
   at the touch) is the binding constraint and gives a lower bound.
3. **Fees are excluded.** Real returns are worse than shown.
4. **Timing measured from settlement, not from kickoff**, so the tight-spread
   bucket is probably contaminated by in-game quotes, when books naturally
   tighten — its median volume is 136,817 and not one of its 444 markets went
   untraded, which is what in-play quotes look like. **This cuts directly against
   Finding 2's tight-spread row**, which is the evidence that there's no edge
   where there *is* liquidity: that +3.21¢ null may be a null about in-play
   pricing rather than pre-game pricing. The −24.26¢ wide-spread result does not
   depend on it. The capture now records actual event start time for this reason.
5. **Many comparisons across leagues and buckets**, and observations cluster by
   week and by team — so individual sub-results deserve less confidence than
   their test statistics suggest.
6. **Which venue moves first is not answerable here.** Price discovery happens in
   seconds; this capture is hourly. That question needs sub-minute data.
7. MLB and college football aren't on Polymarket, so the cross-venue comparison
   covers four leagues, not six.

---

## Running it unattended, and the failure

The collector ran for 65 days without intervention and then stopped silently on
21 November.

```
Nov 21 02:26:26  python3 invoked oom-killer
Out of memory: Killed process 331013 (python3)
  total-vm:789376kB  anon-rss:758740kB
```

The cause was a single line checking whether the output file was empty, written
as `open(OUT).read() == ""`. That reads the entire file into memory — which was
fine at 2MB and fatal at 118MB, on a server with 961MB of RAM and no swap. It
was always going to die; it just needed the file to grow enough first.

Found by noticing the run log stopped mid-cycle — the Kalshi write succeeded at
02:26:21 and the Polymarket write three seconds later never happened — then
confirmed in the kernel log. Fixed by checking the file size instead of reading
it, adding swap, and wrapping each venue separately so one API failure can't take
down the other.

---

## Reproducing the figures

Every chart above regenerates from committed data with one command:

```bash
python analysis/09_figures.py      # rewrites all four PNGs in figures/
```

Two derived files are committed to make that work: **`pre_event.csv`** (4,586
settled markets, one pre-event quote each — Findings 1–3) and
**`xvenue_all.csv`** (28,519 cycle-aligned cross-venue observations on 527
events — Finding 4). The script asserts that the 50–60¢ band holds 928 markets
and that the spread strata sum to it, so it fails loudly rather than drawing a
table that doesn't reconcile.

The full chain from raw capture — `01` through `08` — needs `captures.csv`
(118MB) and `outcomes.csv`, which are not committed. Those regenerate by running
`pipeline/` against both exchanges, **but not for this window**: the capture is
live-only, neither venue publishes order-book history, and the 2026-09-18 to
2026-11-21 period cannot be re-collected by anyone, including me. The method
reproduces; this dataset doesn't.

## Layout

```
pipeline/         the collectors: Kalshi, Polymarket, scheduler, outcomes
analysis/         numbered 01–10, run in order; 09 regenerates every figure
                  from the committed CSVs, 10 re-runs the cross-venue result
                  at tighter match tolerances
figures/          the four charts above
data/             2,000-row samples of the raw capture format
pre_event.csv     committed — input to 09, Findings 1–3
xvenue_all.csv    committed — input to 09, Finding 4
```
