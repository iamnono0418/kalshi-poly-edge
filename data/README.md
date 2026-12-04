# Data

The full capture is not committed — `captures.csv` is ~118 MB and regenerates
from `pipeline/`. Two 2,000-row samples are included so the analysis scripts
can be read and traced without the full files.

| file | rows | period |
|---|---|---|
| `captures.csv` (not committed) | 635,293 | 2026-09-18 → 2026-11-21, 65 consecutive days, no gaps |
| `outcomes_clean.csv` (not committed) | 24,804 | settled Kalshi markets, 6 series |
| `sample_captures.csv` | 2,000 | head of the above |
| `sample_outcomes.csv` | 2,000 | head of the above |

## Schema — captures

`capture_ts, venue, series, ticker, event_ticker, title, yes_bid, yes_ask,
no_bid, no_ask, yes_ask_depth, yes_bid_depth, fair_yes, fair_no, overround,
volume, flag`

v2 of the schema (from 2026-12-03) adds `yes_mid`, `occurrence_datetime`,
`close_time`, `expected_expiration_time`, `open_interest`.

Two naming notes that matter when reading the v1 data:

- **`overround` is not an overround.** Kalshi's NO book is mechanically
  `1 − YES` (`max |no_ask − (1−yes_bid)| = 1.1e-16`), so there is no two-sided
  vig to remove. The column holds the bid–ask spread.
- **`fair_yes` is ask-normalised**, not the midpoint. It is pulled toward 0.50
  on 100% of rows, by up to 8.1 points. `yes_mid` was added in v2 for this
  reason. Switching between them moves Brier 0.2133 → 0.2127.
