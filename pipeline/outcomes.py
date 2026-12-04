"""Stage 2.5 -- capture OUTCOMES (who won) for settled Kalshi games.

The price capture (pull.py / poly_pull.py) records what the market cost.
This records HOW IT RESOLVED -- did the YES side win or not. Without this,
you have prices but no answer key, and calibration is impossible.

Kept SEPARATE from the price capture:
- prices go to captures.csv (many rows per game, over time)
- outcomes go to outcomes.csv (ONE row per game, once it settles)
- later, calibration JOINS them on `ticker`.

HOW KALSHI REPORTS OUTCOMES (verified from the live API 2026-09):
- status "finalized" (or "settled") = the market is resolved.
- "result" = "yes"  -> the YES side won.
  "result" = "no"   -> the NO side won.
- "ticker" identifies the exact market, matching the ticker in captures.csv.

=========================  FIX LOG 2026-12-01  =========================
TWO silent data-loss bugs fixed. Both failed quietly -- the script printed
a happy number and you lost rows without any error.

BUG 1 -- NO CURSOR PAGING.
  The old pull_settled() asked for limit=1000 and stopped. Kalshi returns
  at most one page per request plus a `cursor` pointing at the next page.
  With no cursor loop you silently capped at 1000 settled markets per
  series, forever. Fixed by fetch_all(), which follows the cursor until
  Kalshi stops handing one back.

BUG 2 -- THE MOVING HISTORICAL CUTOFF.
  Kalshi retires settled markets off /markets onto /historical/markets
  after a cutoff date, and THAT CUTOFF MOVES FORWARD. On 2026-11-19 it was
  2026-09-18; on 2026-12-01 it was 2026-10-01. captures.csv starts
  2026-09-18, so the oldest ~2 weeks of games are already gone from the
  live endpoint, and more will slide off every week.
  Fixed by pulling BOTH endpoints and merging on ticker.
  Check the live boundary any time with:
      curl https://external-api.kalshi.com/trade-api/v2/historical/cutoff
========================================================================
"""

import csv
import datetime
import time
import requests

BASE = "https://external-api.kalshi.com/trade-api/v2"

# Same leagues as the price capture. Only these get outcome-checked.
SERIES = [
    "KXMLBGAME",
    "KXNFLGAME",
    "KXNCAAFGAME",
    "KXNBAGAME",
    "KXNHLGAME",
    "KXUFCFIGHT",
]

OUT = "outcomes.csv"

FIELDS = [
    "ticker",          # market id -- JOINS to captures.csv
    "event_ticker",    # the game
    "series",          # league
    "title",           # readable
    "result",          # "yes" or "no" -- WHO WON
    "settlement_ts",   # when it resolved
    "source",          # "live" or "historical" -- which endpoint found it
    "capture_ts",      # when WE recorded it
]

PAGE_LIMIT = 1000     # max rows Kalshi returns per request
MAX_PAGES = 200       # safety stop: 200 x 1000 = 200k markets per series
SLEEP = 0.2           # be polite between requests


def fetch_all(url, series, status=None):
    """Page through EVERY result for one series by following the cursor.

    This is the fix for Bug 1. The shape of a cursor-paged API:

        page 1 -> {"markets": [...1000...], "cursor": "abc"}
        page 2 -> {"markets": [...1000...], "cursor": "def"}   (send cursor=abc)
        page 3 -> {"markets": [...217...],  "cursor": ""}      (send cursor=def)

    You keep sending back the cursor you were last given until Kalshi hands
    you an empty one. That empty cursor is the only signal that you're done.

    Three independent stop conditions, because an infinite loop against a
    live API is worse than missing data:
      - empty cursor      (the normal, correct ending)
      - repeated cursor   (API misbehaving -- would otherwise loop forever)
      - MAX_PAGES         (last-resort backstop; warns loudly if hit)
    """
    rows = []
    cursor = None
    seen_cursors = set()

    for page in range(1, MAX_PAGES + 1):
        params = {"series_ticker": series, "limit": PAGE_LIMIT}
        if status:
            params["status"] = status
        if cursor:
            params["cursor"] = cursor

        r = requests.get(url, params=params, timeout=30)
        r.raise_for_status()
        data = r.json()

        markets = data.get("markets", [])
        rows.extend(markets)
        cursor = data.get("cursor")

        if not markets:
            break
        if not cursor:
            break
        if cursor in seen_cursors:
            print(f"      WARNING: cursor repeated at page {page} -- stopping")
            break

        seen_cursors.add(cursor)
        time.sleep(SLEEP)
    else:
        # for/else: runs only if the loop finished without break -> we hit
        # MAX_PAGES and there is probably MORE data we did not fetch.
        print(f"      WARNING: hit MAX_PAGES={MAX_PAGES} for {series} -- raise it")

    return rows


def load_existing(path):
    """Return the set of tickers already recorded, so reruns don't duplicate.
    First run: empty set (file doesn't exist yet).
    """
    seen = set()
    try:
        with open(path, newline="") as f:
            for row in csv.DictReader(f):
                seen.add(row["ticker"])
    except FileNotFoundError:
        pass
    return seen


def main():
    capture_ts = datetime.datetime.now(datetime.timezone.utc).isoformat()
    seen = load_existing(OUT)
    print(f"starting with {len(seen)} outcomes already on file\n")

    new_rows = []

    for series in SERIES:
        print(f"{series}")

        # Bug 2 fix: ask BOTH endpoints. A game is on exactly one of them
        # depending on which side of the moving cutoff it settled.
        sources = [
            ("live",       f"{BASE}/markets",            "settled"),
            ("historical", f"{BASE}/historical/markets", None),
        ]

        for label, url, status in sources:
            try:
                markets = fetch_all(url, series, status)
            except Exception as e:
                # One endpoint failing must not kill the whole run -- log it
                # loudly and carry on. Same rule as loop.py.
                print(f"    {label}: FAILED -- {type(e).__name__}: {e}")
                continue

            added = 0
            for m in markets:
                ticker = m.get("ticker")
                result = m.get("result")

                if not ticker or ticker in seen:
                    continue
                if result not in ("yes", "no"):
                    continue

                new_rows.append({
                    "ticker": ticker,
                    "event_ticker": m.get("event_ticker"),
                    "series": series,
                    "title": m.get("title"),
                    "result": result,
                    "settlement_ts": m.get("settlement_ts"),
                    "source": label,
                    "capture_ts": capture_ts,
                })
                seen.add(ticker)
                added += 1

            print(f"    {label}: {len(markets)} fetched, {added} new")

    # append only the NEW outcomes; write header if the file is new.
    try:
        new_file = open(OUT).read() == ""
    except FileNotFoundError:
        new_file = True

    with open(OUT, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new_file:
            w.writeheader()
        for row in new_rows:
            w.writerow(row)

    print(f"\nrecorded {len(new_rows)} new outcomes to {OUT} at {capture_ts}")


if __name__ == "__main__":
    main()
