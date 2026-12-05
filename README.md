# kalshi-poly-edge

I recorded the order book on Kalshi and Polymarket every hour for 65 days, then
used it to test two things: whether their sports prices are accurate, and
whether the price differences between them are big enough to trade.

Answers: the prices are accurate. The differences are not tradeable. The one
result that looked tradeable was a measurement error, and finding that is the
point of the project.

---

## The question

Prediction markets trade contracts that pay $1 if something happens and $0 if it
doesn't. A contract at 60¢ means the market thinks the event is 60% likely. Once
the event resolves, you can check whether it was right.

Two things follow from that:

1. You can grade a market's forecasts against what actually happened.
2. If two exchanges price the same game differently, the gap might be money.

Neither Kalshi nor Polymarket publishes historical order books, so answering
either question requires recording the data live.

## Method

A collector ran every hour from 2026-09-18 to 2026-11-21, 65 days with no gaps.
For each market on each venue it saved the best bid, the best ask, and the
number of contracts available at each. 635,293 observations across six leagues.

A second collector pulled settled results, which provide the answer key. 24,804
of them. 99.3% of price observations matched to an outcome.

Grading uses the **Brier score**: the average of (price − outcome)², where
outcome is 1 or 0. Lower is better. A perfect forecaster scores 0. Guessing
50/50 every time scores 0.25.

## Result 1 — the prices are accurate

Group markets by price, then check how often those things happened. If the
market is honest, 70¢ contracts should win about 70% of the time.

![reliability curve](figures/01_reliability_curve.png)

Across 4,586 settled markets the Brier score is **0.2133**, against 0.25 for a
coin flip. Real skill, but modest, which is what you expect for sports.

## Result 2 — the apparent mispricing is a measurement error

The curve has a bulge. Contracts priced near 54¢ won 59% of the time, across
nearly a thousand markets. That looks like 5¢ of free money.

The problem is what "priced at 54¢" means. A market has two prices, a bid and an
ask, and calibration needs one number per market. So everyone summarises the
book into a single number somewhere in the middle.

In a normal market that's fine. Bid 53, ask 55, and every possible summary lands
within a cent of both. In a dead market it isn't fine, because the two ends are
nowhere near each other.

Splitting the 928 markets priced 50–60¢ by how wide their spread was:

| spread | markets | summary price | actually won | P&L buying at the ask | t |
|---|---|---|---|---|---|
| ≤2¢ | 444 | 54.8¢ | 58.6% | +3.21¢ | +1.38 |
| 2–6¢ | 72 | 55.0¢ | 50.0% | −6.89¢ | −1.17 |
| 6–15¢ | 34 | 54.1¢ | 61.8% | +1.71¢ | +0.20 |
| **>15¢** | **378** | **53.6¢** | **61.4%** | **−24.26¢** | **−9.52** |

The bottom row is the result. Those markets averaged a **bid of 25¢ and an ask
of 85.6¢**. The summary said 53.6¢. The raw midpoint said 55.3¢. Neither was a
price you could trade at — you would have paid 85.6¢ for something that happened
61.4% of the time, and lost 24¢ a contract.

Two things worth noting:

- **Which summary you use doesn't matter.** Recomputing the whole calibration on
  the raw midpoint moved the Brier score from 0.2133 to 0.2127 and left the
  bulge in place. The problem isn't picking the wrong middle. It's quoting any
  middle in a book nobody trades in.
- **375 of those 378 markets were college football**, which is where the entire
  apparent effect came from in the first pass.

## Result 3 — the other side of the trade doesn't work either

If buying loses money, does selling make it? Posting an order and waiting earns
the spread instead of paying it.

![taker vs maker](figures/02_taker_vs_maker.png)

On paper that's +35¢ a contract in the dead markets, which is just the spread
restated. Then:

![volume vs spread](figures/03_volume_vs_spread.png)

**70.9% of those markets never had a single trade.** Median volume is zero. The
spreads are wide because nobody is there, so a resting order never fills. The
+35¢ is profit on trades that cannot happen.

In this sample, the markets with an apparent edge and the markets with
counterparties are different markets.

## Result 4 — the two exchanges agree, and the gap is too small to trade

![cross venue](figures/04_cross_venue.png)

28,519 observations captured simultaneously on both venues, across 527 events in
NHL, NFL, NBA and UFC.

| | |
|---|---|
| median disagreement between venues | 0.50¢ |
| median spread, each venue | 1¢ |
| cost to cross both books | ~2¢ |
| median result of trading the gap | −1.0¢ |
| observations with a gap above 2¢ | 1.27% |

The venues disagree by about a quarter of what it costs to act on the
disagreement.

This matches independent work. A Northwestern undergraduate study
([Ryan & Kuyper, 2026](https://github.com/dylanmryan/calibrating-the-crowd))
compared both venues against an eleven-book sportsbook consensus across 5,333
games and found Brier scores within 0.001 of each other.

---

## Why this is worth writing down

**1,199 of the 4,586 markets never traded at all.** Published work on prediction
market calibration generally measures every listed market, using midpoints,
without order-book data. A quarter of that sample is prices nobody transacted
at, and nothing in a price file marks which ones.

This project's own first pass made that mistake. The college football result
survived a reliability curve, a Brier score and a league-by-league breakdown
before a spread test and a volume check killed it. That is what the order book
is for.

## What this doesn't prove

1. **Quotes are near-simultaneous, not millisecond-simultaneous.** The two
   collectors run back to back, 99.5% of cycles align within 60 seconds.
   Tightening the matching tolerance to 2 minutes drops 10 of 28,519
   observations and changes no headline number. But real arbitrage operates in
   milliseconds, so the 6.2% of observations showing a positive gap may be
   staleness I can't detect at hourly sampling.
2. **No Polymarket depth.** Their endpoint doesn't return it, so the cross-venue
   result answers "is there an edge at minimum size," not "how much size fits."
3. **Fees are excluded.** Real returns are worse.
4. **Timing is measured from settlement, not kickoff.** The tight-spread bucket
   is probably contaminated by in-play quotes — its median volume is 136,817 and
   none of its 444 markets went untraded. That cuts against Result 2's top row
   specifically, which is the evidence that there's no edge where there is
   liquidity. The −24.26¢ result doesn't depend on it.
5. **Many comparisons across leagues and buckets**, with observations clustered
   by week and team, so individual sub-results deserve less confidence than
   their test statistics suggest.
6. **Which venue moves first is unanswerable here.** That needs sub-minute data.
7. MLB and college football aren't on Polymarket, so the cross-venue comparison
   covers four leagues, not six.

---

## The data

| | |
|---|---|
| window | 2026-09-18 to 2026-11-21, 65 days, no gaps |
| price observations | 635,293 (525,858 Kalshi, 109,434 Polymarket) |
| settled outcomes | 24,804 |
| matched to an outcome | 521,928 rows, 99.3% |
| leagues | MLB, NFL, NCAAF, NBA, NHL, UFC |
| events on both venues | 565 — 305 NHL, 127 NFL, 70 NBA, 63 UFC |

### Three problems the data forced

**86% of the answer key was missing.** The outcomes collector requested one page
of results and only queried the live endpoint. Kalshi moves settled markets to a
historical endpoint once they age out, so four of six leagues returned zero
while thousands sat in the archive. Adding paging and the second endpoint took
the outcome set from 3,387 to 24,804.

**Kalshi has no bookmaker's margin.** I assumed it did. The NO side is
mechanically `1 − YES`; the largest discrepancy across the whole dataset is
1.1e-16. There is one book viewed from two directions. The column I had labelled
`overround` was measuring the spread.

**The venues structure markets differently.** Kalshi lists two contracts per
game, one per team. Polymarket lists one, and which team it refers to is implied
by the URL rather than stated. I resolved it with one fixed rule — Polymarket's
yes side is the first team in the slug — and validated it: median error 0.0099
under the rule against 0.1814 reversed. Orientation was deliberately not chosen
per-event by picking whichever assignment minimised the gap, which would have
biased every measured gap toward zero.

## The collector died on day 65

```
Nov 21 02:26:26  python3 invoked oom-killer
Out of memory: Killed process 331013 (python3)
  total-vm:789376kB  anon-rss:758740kB
```

One line checked whether the output file was empty by writing
`open(OUT).read() == ""`. That reads the whole file into memory. Fine at 2MB,
fatal at 118MB on a 961MB box with no swap.

I found it because the run log stopped mid-cycle: the Kalshi write succeeded at
02:26:21 and the Polymarket write three seconds later never happened. The kernel
log confirmed it. Fixed by checking file size instead of reading, adding swap,
and wrapping each venue separately so one failure can't take down the other.

## Running it

Both files the figures depend on are committed:

```
python analysis/09_figures.py
```

- `pre_event.csv` — 4,586 settled markets, one observation each. Results 1–3.
- `xvenue_all.csv` — 28,519 cross-venue observations. Result 4.

The script checks that the spread buckets sum to the parent bucket and stops if
they don't, so a figure can't silently disagree with the table above it.

The raw capture (`captures.csv`, 635,293 rows) and the intermediate joins aren't
committed. To rebuild from scratch:

```
pipeline/loop.py                       -> captures.csv, outcomes.csv
analysis/01_clean_outcomes.py          -> outcomes_clean.csv
analysis/02_join_prices_to_outcomes.py -> joined.csv
analysis/04_time_horizon.py            -> pre_event.csv
analysis/06_match_events.py            -> matched_events.csv
analysis/06b_match_ufc.py              -> matched_ufc.csv
analysis/08_cross_venue.py             -> xvenue_all.csv
```

Running the collector reproduces the method, not the data. The order books of
September to November 2026 no longer exist anywhere.

## Layout

```
pipeline/   the collectors: Kalshi, Polymarket, scheduler, outcomes
analysis/   numbered 01-10, run in order; 09 draws the figures,
            10 re-runs Result 4 at tighter match tolerances
figures/    the four charts above
data/       2,000-row samples and a schema description
```

`CORRECTIONS.md` records numbers that were wrong in earlier drafts and how they
were fixed.
