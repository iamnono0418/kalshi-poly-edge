"""Venue quote -> implied probability -> de-vigged two-sided market.

Stage 1. Pure Python, no libraries. Nothing in here knows what a fight,
an election, or a Fed decision is -- that's the category-agnostic rule.
"""


# ---------------------------------------------------------------- live formats

def kalshi_to_prob(cents):
    """Kalshi quotes cents. 60 -> 0.60"""
    return cents / 100


def poly_to_prob(price):
    """Polymarket quotes dollars as a string. "0.58" -> 0.58

    Already a probability. The float() is just parsing the API's string.
    """
    return float(price)


# ------------------------------------------------------------------- the core

def devig(p_yes, p_no):
    """Normalize two raw probabilities so they sum to exactly 1.

    The two sides of a binary market sum above 1; the excess is vig (a book's
    margin) or spread (an exchange). Divide each by the total to strip it.

        devig(0.60, 0.44) -> (0.5769..., 0.4230...)

    Needs BOTH sides. A one-sided quote can't be de-vigged, only guessed at.
    """
    total = p_yes + p_no
    return p_yes / total, p_no / total


def overround(p_yes, p_no):
    """How far the two sides sum from 100%.

    +0.04 = four points of vig/spread. NEGATIVE = arb: both sides together
    cost less than the $1 one of them is guaranteed to pay.

    Exists because devig computes this total internally and then throws it
    away. Keeping it gives the spread proxy, the thin-market filter, and the
    arb detector for free.
    """
    return p_yes + p_no - 1


# -------------------------------------------------------------- vestigial
# Sportsbook era (Pinnacle quoted decimal, FanDuel American). Both work.
# Nothing in the pipeline calls them. Do not extend.

def american_to_prob(odds):
    """American odds -> implied probability. -150 -> 0.60, +130 -> 0.4348"""
    return -odds / (-odds + 100) if odds < 0 else 100 / (odds + 100)


def decimal_to_prob(odds):
    """Decimal odds -> implied probability. 2.50 -> 0.40

    NOTE: decimal odds are total payout per $1 staked. This is NOT
    Polymarket's 0.58, which is already a probability.
    """
    return 1 / odds


# ------------------------------------------------------------------ checks
# Not the program. Delete this block and the converter behaves identically.

if __name__ == "__main__":
    assert kalshi_to_prob(60) == 0.60
    assert poly_to_prob("0.58") == 0.58

    # a Kalshi market: YES 60c, NO 44c -> 4 points of spread
    yes, no = kalshi_to_prob(60), kalshi_to_prob(44)
    fair_yes, fair_no = devig(yes, no)
    print(f"raw     {yes:.4f} / {no:.4f}   overround {overround(yes, no):+.4f}")
    print(f"de-vig  {fair_yes:.4f} / {fair_no:.4f}   sums to {fair_yes + fair_no:.4f}")

    # arb: two sides summing under 1 -> negative overround
    print(f"arb     overround {overround(0.48, 0.50):+.4f}")

    assert abs(fair_yes + fair_no - 1.0) < 1e-9
    assert overround(0.48, 0.50) < 0
    print("checks passed")
