"""Stage 3 -- run the Kalshi AND Polymarket pulls on a schedule, unattended.

Calls pull.py (Kalshi) and poly_pull.py (Polymarket) once per INTERVAL_SECONDS
and writes one vitals line per venue per cycle, so a dead leg is visible in the
log instead of silently vanishing.

HISTORY
- 2026-11-21 02:26 UTC: OOM-killed. Cause was `open(OUT).read() == ""` used to
  test file emptiness -- it loaded the whole 118MB CSV into RAM every cycle and
  hit 758MB RSS on a 961MB box with no swap. Now uses os.path.getsize().
  Also added 2GB swap and v2 schema the same night.
- Each venue is wrapped separately: if Poly's API blips, Kalshi still records.
"""

import os
import time
import datetime
import traceback
import csv

import pull as p
import poly_pull as pp

INTERVAL_SECONDS = 3600      # seconds between pulls. 3600 = 1 hour.
LOG = "run_log.txt"


def log_line(text):
    stamp = datetime.datetime.now(datetime.timezone.utc).isoformat()
    line = f"{stamp} | {text}"
    print(line, flush=True)
    with open(LOG, "a") as f:
        f.write(line + "\n")


def _append(rows, out, fields):
    """Append rows to `out`, writing the header only when the file is new.

    Uses getsize(), NOT read() -- see the OOM note in the module docstring.
    """
    new_file = (not os.path.exists(out)) or os.path.getsize(out) == 0
    with open(out, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        if new_file:
            w.writeheader()
        for r in rows:
            w.writerow(r)


def _breakdown(rows, key="series", order=None):
    """"nhl=18 nfl=10 ..." sorted by count desc, or in `order` if given."""
    counts = {}
    for r in rows:
        k = r.get(key)
        counts[k] = counts.get(k, 0) + 1
    keys = order if order is not None else sorted(counts, key=counts.get, reverse=True)
    return " ".join(f"{k}={counts.get(k, 0)}" for k in keys)


def run_kalshi():
    capture_ts = datetime.datetime.now(datetime.timezone.utc).isoformat()
    pairs = p.pull_all(p.SERIES)
    rows = [p.to_row(series, m, capture_ts) for series, m in pairs]
    _append(rows, p.OUT, p.FIELDS)
    flagged = sum(1 for r in rows if r["flag"])
    # show every configured series even at 0, so an empty league is loud
    return f"KALSHI pulled={len(rows)} flagged={flagged} | {_breakdown(rows, order=p.SERIES)} | ok"


def run_poly():
    capture_ts = datetime.datetime.now(datetime.timezone.utc).isoformat()
    events = pp.pull_games()
    rows = []
    for e in events:
        rows.extend(pp.to_rows(e, capture_ts))
    _append(rows, pp.OUT, pp.FIELDS)
    flagged = sum(1 for r in rows if r["flag"])
    return (f"POLY pulled={len(rows)} flagged={flagged} events={len(events)} "
            f"| {_breakdown(rows)} | ok")


def main():
    log_line(f"LOOP START -- Kalshi ({len(p.SERIES)} series) + Poly every {INTERVAL_SECONDS}s. Ctrl+C to stop.")
    while True:
        # each venue in its own try: one API blip must not cost the other leg
        for name, fn in (("KALSHI", run_kalshi), ("POLY", run_poly)):
            try:
                log_line(fn())
            except Exception:
                log_line(f"ERROR -- {name} pull failed this cycle, continuing:")
                log_line(traceback.format_exc().strip())
        time.sleep(INTERVAL_SECONDS)


if __name__ == "__main__":
    main()
