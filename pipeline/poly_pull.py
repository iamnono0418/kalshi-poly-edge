"""Stage 2 (Poly side) -- pull Polymarket sports GAME-WINNERS, map to the SAME
schema as the Kalshi pull.py, append to the SAME captures.csv.

This is the Poly twin of pull.py. Same output columns, so Kalshi and Poly rows
live in one CSV and line up for cross-venue analysis later. The ONLY real
differences from Kalshi are where the data lives in Poly's JSON:

POLY STRUCTURE (learned from the live API 2026-09):
- Endpoint: gamma-api.polymarket.com/events  (no auth for reads)
- tag_id=100639 = "Games" (filters OUT season-long futures/awards)
- Each event has an inner "markets" list; each market has:
    - "sportsMarketType": "moneyline"  <-- THE WINNER MARKET. We keep ONLY these.
      (everything else -- totals, handicaps, "most drakes" -- is a prop; skipped)
    - "bestBid" / "bestAsk"  <-- real executable prices, already in the response
      (dollar floats already, e.g. 0.022 -- same as a probability, no /100)
    - "outcomes": ["Yes","No"] OR ["TeamA","TeamB"] -- the two sides
    - "outcomePrices": ["0.51","0.49"] -- fallback price if bestBid/Ask missing
- Each event has "teams": [{name, abbreviation, league}] -- the MATCH KEY for
  pairing with Kalshi later (teams + date), and a clean title.

WHY THIS MATTERS: Kalshi gives yes/no asks directly. Poly gives bestBid/bestAsk
per token. We map Poly's YES side to yes_bid/yes_ask and derive the NO side
(no_ask = 1 - yes_bid, no_bid = 1 - yes_ask) so the row looks identical to a
Kalshi row and feeds the same devig/overround.
"""

import csv
import datetime
import json
import os
import requests

# reuse Stage 1's core -- same math as Kalshi. Poly prices are already
# probabilities (dollar floats), so straight into devig, no conversion.
from converter import devig, overround

BASE = "https://gamma-api.polymarket.com"

# tag_id 100639 = "Games" (drops season-long futures/awards).
# We pull events, then keep only the moneyline (winner) market inside each.
GAMES_TAG = 100639

OUT = "captures_v2.csv"   # SAME file as Kalshi -- rows share the schema

# ---- LEAGUE WHITELIST (added 2026-12-03) -----------------------------------
# WHY: the Games tag returns EVERY sport Poly lists -- Turkish soccer, CS:GO,
# Korean baseball, college hoops. Only ~36% of captured Poly rows were in a
# league Kalshi also lists, so most of the capture had no twin to match against.
# Keep only leagues that pull.py's SERIES also covers. Set to None to capture
# everything again.
# NOTE: "mlbb" is Mobile Legends (an esport), NOT baseball. Do not add it.
TARGET_LEAGUES = {
    "nhl",            # KXNHLGAME
    "nfl",            # KXNFLGAME
    "nba",            # KXNBAGAME
    "mlb",            # KXMLBGAME
    "ncaaf", "cfb",   # KXNCAAFGAME  (Poly uses both spellings)
    "ufc", "mma", "zuffa",   # KXUFCFIGHT
}

# EXACT same columns as the Kalshi pull.py, so both venues line up in one CSV.
FIELDS = [
    "capture_ts", "venue", "series", "ticker", "event_ticker", "title",
    "yes_bid", "yes_ask", "no_bid", "no_ask",
    "yes_mid",
    "yes_ask_depth", "yes_bid_depth",
    "fair_yes", "fair_no", "overround",
    "volume", "flag",
    "occurrence_datetime",
    "close_time", "expected_expiration_time",
    "open_interest",
]


def parse(x):
    """Poly gives a number or a numeric string. Float it; None/'' stays None."""
    if x in (None, ""):
        return None
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def pull_games(limit=1000, days_ahead=3):
    """Pull active, open Poly events under the Games tag, for games happening
    from NOW to `days_ahead` days out.

    THE DATE WINDOW IS THE KEY FIX: without it, Poly's active/open pool spans
    MANY months (stale April stragglers -> today -> December futures), and you
    get the wrong slice. Filtering end_date to [today, today+3d] isolates the
    CURRENT game slate -- the games that actually match Kalshi's current games.

    The window is computed automatically each run, so you never hand-edit dates.
    """
    now = datetime.datetime.now(datetime.timezone.utc)
    end_min = now.strftime("%Y-%m-%dT00:00:00Z")
    end_max = (now + datetime.timedelta(days=days_ahead)).strftime("%Y-%m-%dT00:00:00Z")

    r = requests.get(
        f"{BASE}/events",
        params={
            "tag_id": GAMES_TAG,
            "active": "true",
            "closed": "false",
            "end_date_min": end_min,   # games ending no earlier than today
            "end_date_max": end_max,   # ...and no later than a few days out
            "limit": limit,
        },
        timeout=30,
    )
    r.raise_for_status()
    return r.json()


def _league_of(event):
    """Best-effort league tag, e.g. 'nba', 'lol', 'wta'. Used as `series` so
    Poly rows carry the same league-tagging idea as Kalshi rows.

    Poly puts league on the teams and/or a 'sport' block; fall back to the
    event title if neither is present.
    """
    teams = event.get("teams") or []
    if teams and teams[0].get("league"):
        return teams[0]["league"]
    sport = event.get("sport") or {}
    if sport.get("sport"):
        return sport["sport"]
    return "unknown"


def to_rows(event, capture_ts):
    """Turn ONE Poly event into rows -- one row per moneyline market inside it.

    An event bundles many markets (winner + props). We keep ONLY the winner
    (sportsMarketType == 'moneyline') and skip every prop. Most events have
    exactly one moneyline market; some (soccer with a draw) have a couple.
    """
    rows = []
    league = _league_of(event)

    # LEAGUE FILTER: skip anything Kalshi doesn't list, so every Poly row we
    # store has a possible Kalshi twin.
    if TARGET_LEAGUES is not None and (league or "").lower() not in TARGET_LEAGUES:
        return rows

    for m in event.get("markets", []):
        # KEEP ONLY THE WINNER MARKET. Everything else is a prop -> skip.
        if m.get("sportsMarketType") != "moneyline":
            continue

        # Poly's YES-side executable prices. bestBid/bestAsk are the real book
        # touch; fall back to outcomePrices (a mid/last) if the book is empty.
        yes_bid = parse(m.get("bestBid"))
        yes_ask = parse(m.get("bestAsk"))

        if yes_bid is None or yes_ask is None:
            # fallback: outcomePrices is a JSON string like '["0.51","0.49"]'
            try:
                prices = json.loads(m.get("outcomePrices") or "[]")
                if len(prices) == 2:
                    p_yes = parse(prices[0])
                    # with only a single price we can't form a real bid/ask;
                    # use it for both so the row still carries a probability.
                    yes_bid = yes_bid if yes_bid is not None else p_yes
                    yes_ask = yes_ask if yes_ask is not None else p_yes
            except (ValueError, TypeError):
                pass

        # Derive the NO side from the YES side (binary market identity):
        #   buying NO == selling YES, so  no_ask = 1 - yes_bid ,  no_bid = 1 - yes_ask
        no_ask = round(1 - yes_bid, 4) if yes_bid is not None else None
        no_bid = round(1 - yes_ask, 4) if yes_ask is not None else None

        # De-vig using the two ASKS, exactly like Kalshi (yes_ask + no_ask).
        # flag-and-keep: if either ask is missing, store raw, flag, don't drop.
        if yes_ask is None or no_ask is None:
            fair_yes = fair_no = orr = None
            flag = "one_sided"
        else:
            fy, fn = devig(yes_ask, no_ask)
            fair_yes, fair_no = round(fy, 4), round(fn, 4)
            orr = round(overround(yes_ask, no_ask), 4)
            flag = ""

        rows.append({
            "capture_ts": capture_ts,
            "venue": "poly",                          # <-- the venue tag
            "series": league,                         # league, mirrors Kalshi's series
            "ticker": m.get("conditionId"),           # Poly's unique market id
            "event_ticker": event.get("ticker"),      # the event (game) id
            "title": event.get("title"),              # "Team A vs Team B"
            "yes_bid": yes_bid, "yes_ask": yes_ask,
            "no_bid": no_bid, "no_ask": no_ask,
            "yes_mid": (round((yes_bid + yes_ask) / 2, 4)
                        if (yes_bid is not None and yes_ask is not None) else None),
            # Poly's gamma response doesn't give depth-at-touch here; leave blank.
            "yes_ask_depth": None, "yes_bid_depth": None,
            "fair_yes": fair_yes, "fair_no": fair_no, "overround": orr,
            "volume": m.get("volumeNum"), "flag": flag,
            # Poly's event-level timing; the closest analogue to Kalshi's
            # occurrence_datetime / close_time.
            "occurrence_datetime": event.get("startDate") or event.get("gameStartTime"),
            "close_time": event.get("endDate"),
            "expected_expiration_time": event.get("endDate"),
            "open_interest": m.get("openInterest"),
        })

    return rows


def main():
    capture_ts = datetime.datetime.now(datetime.timezone.utc).isoformat()
    events = pull_games()

    all_rows = []
    for e in events:
        all_rows.extend(to_rows(e, capture_ts))

    # append, don't overwrite; write header only if the file is new/empty.
    # size check, not a full read -- a full read OOM-killed the loop 2026-11-21
    new_file = (not os.path.exists(OUT)) or os.path.getsize(OUT) == 0

    with open(OUT, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new_file:
            w.writeheader()
        for row in all_rows:
            w.writerow(row)

    print(f"wrote {len(all_rows)} poly winner-rows to {OUT} at {capture_ts} "
          f"from {len(events)} events")


if __name__ == "__main__":
    main()
