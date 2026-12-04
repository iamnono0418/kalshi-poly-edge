"""Stage 2/3 -- pull one or MANY Kalshi series, convert, append to CSV.

Public market-data endpoint. NO auth/API key needed for reading prices.
For each series in SERIES: hits GET /markets, maps each market's JSON into
the shared schema, runs the two ASKS through the Stage 1 converter, appends
one row per market to a CSV.

CHANGE FROM SINGLE-SERIES VERSION:
- SERIES is now a LIST of tickers, not one string.
- pull() takes one ticker and returns its markets (unchanged).
- pull_all() loops over the whole list and returns every market, each
  tagged with which series it came from.
Out-of-season leagues in the list just return 0 markets -- harmless, they
add an empty pull, no error. When a season ends / starts, edit SERIES.

FINDING (2026-09, from live data): the API returns DOLLAR STRINGS ("0.43"),
not cents (43). So we PARSE the string (like Poly) -- we do NOT divide by 100.
"""

import csv
import datetime
import os
import requests

# reuse Stage 1's core -- devig + overround take probabilities, whatever
# produced them. We do NOT use kalshi_to_prob here (API gives dollars).
from converter import devig, overround

BASE = "https://external-api.kalshi.com/trade-api/v2"

# ---- THE LIST. Edit this when seasons change. -------------------------------
# In season right now (Sept): MLB, NFL, college football.
# When NBA/NHL start (Oct) add "KXNBAGAME" / "KXNHLGAME".
# When a season ends, delete its line. Out-of-season ones just pull 0 rows,
# so a stale entry isn't dangerous -- just wasteful.
SERIES = [
    "KXMLBGAME",     # MLB
    "KXNFLGAME",     # NFL
    "KXNCAAFGAME",   # College football
    "KXNBAGAME",     # NBA -- thin/empty until Oct, then lights up
    "KXNHLGAME",     # NHL -- thin/empty until Oct, then lights up
    "KXUFCFIGHT",    # UFC fight winner
]

OUT = "captures_v2.csv"   # schema changed 2026-12-03 (added yes_mid, close_time); v1 = captures.csv

FIELDS = [
    "capture_ts", "venue", "series", "ticker", "event_ticker", "title",
    "yes_bid", "yes_ask", "no_bid", "no_ask",       # raw dollar strings, always
    "yes_mid",                                      # (yes_bid+yes_ask)/2 -- unbiased midpoint
    "yes_ask_depth", "yes_bid_depth",               # size at the touch
    "fair_yes", "fair_no", "overround",             # derived (blank if one-sided)
    "volume", "flag",
    "occurrence_datetime",                          # when the GAME happens -- splits pre-game vs in-play
    "close_time", "expected_expiration_time",       # hard close / expected settle
    "open_interest",                                # open contracts -- real liquidity signal
]


def parse(x):
    """API gives a dollar string ("0.43") or None. Float-parse; None stays None.

    The dollar string IS the probability, same as Polymarket. No /100.
    """
    return float(x) if x not in (None, "") else None


def pull(series):
    """One GET for ONE series. Returns that series' list of market objects.

    Unchanged from before -- this still handles a single series. pull_all()
    below is what loops over many.
    """
    r = requests.get(f"{BASE}/markets",
                     params={"series_ticker": series, "status": "open"})
    r.raise_for_status()
    return r.json()["markets"]


def pull_all(series_list):
    """Loop over EVERY series in the list, pull each, and return one combined
    list of (series, market) pairs.

    We keep the series ticker paired with each market so to_row() can tag the
    row with which league it came from. An out-of-season series just returns
    [] here and contributes nothing -- no crash, just no rows.
    """
    out = []
    for series in series_list:
        markets = pull(series)          # the same single-series GET as before
        for m in markets:
            out.append((series, m))     # remember which series this came from
    return out


def to_row(series, m, capture_ts):
    """Map one market's JSON -> one schema row. Store raw, derive if possible.

    Now takes `series` too, so the row records which league it belongs to.
    """
    ya = parse(m.get("yes_ask_dollars"))
    na = parse(m.get("no_ask_dollars"))
    yb = parse(m.get("yes_bid_dollars"))
    yes_mid = round((yb + ya) / 2, 4) if (yb is not None and ya is not None) else None

    # flag-and-keep: a missing side can't be de-vigged (no arithmetic on None).
    # Store the raw prices anyway, flag it, never drop it. Junk/wide detection
    # is NOT here -- that threshold is empirical, set later from real data.
    if ya is None or na is None:
        fair_yes = fair_no = orr = None
        flag = "one_sided"
    else:
        # feed the ASKS, not the bids -- or the arb flag fires on every row.
        fy, fn = devig(ya, na)
        fair_yes, fair_no = round(fy, 4), round(fn, 4)
        orr = round(overround(ya, na), 4)
        flag = ""

    return {
        "capture_ts": capture_ts,          # when WE pulled (UTC)
        "venue": "kalshi",
        "series": series,                  # NEW: which league this row is
        "ticker": m.get("ticker"),
        "event_ticker": m.get("event_ticker"),
        "title": m.get("title"),
        "yes_bid": m.get("yes_bid_dollars"), "yes_ask": m.get("yes_ask_dollars"),
        "no_bid": m.get("no_bid_dollars"), "no_ask": m.get("no_ask_dollars"),
        "yes_mid": yes_mid,
        "yes_ask_depth": m.get("yes_ask_size_fp"), "yes_bid_depth": m.get("yes_bid_size_fp"),
        "fair_yes": fair_yes, "fair_no": fair_no, "overround": orr,
        "volume": m.get("volume_fp"), "flag": flag,
        "occurrence_datetime": m.get("occurrence_datetime"),
        "close_time": m.get("close_time"),
        "open_interest": m.get("open_interest_fp"),
        "expected_expiration_time": m.get("expected_expiration_time"),
    }


def main():
    capture_ts = datetime.datetime.now(datetime.timezone.utc).isoformat()
    pairs = pull_all(SERIES)               # every (series, market) across the list

    # append, don't overwrite. write the header only if the file is new.
    # size check, not a full read -- see loop.py note (OOM 2026-11-21)
    new_file = (not os.path.exists(OUT)) or os.path.getsize(OUT) == 0

    with open(OUT, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new_file:
            w.writeheader()
        for series, m in pairs:
            w.writerow(to_row(series, m, capture_ts))

    print(f"wrote {len(pairs)} rows to {OUT} at {capture_ts} "
          f"across {len(SERIES)} series")


if __name__ == "__main__":
    main()
