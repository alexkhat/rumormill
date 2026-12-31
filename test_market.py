# Tests the market rules: shares and cash are never created or destroyed - no API calls

import random
from market import match_orders


def make(name, cash, shares):
    return {"name": name, "cash": cash, "shares": shares}


def totals(people):
    return sum(p["shares"] for p in people), sum(p["cash"] for p in people)


# Test 1: more buyers than sellers -> only what's on offer trades, totals unchanged
a, b, s = make("A", 1000, 0), make("B", 1000, 0), make("S", 0, 3)
before = totals([a, b, s])
result = match_orders([(a, "buy", 2), (b, "buy", 2), (s, "sell", 3)], 100, random.Random(1))
assert result == (4, 3, 3), f"expected 4 wanted, 3 offered, 3 traded - got {result}"
assert totals([a, b, s]) == before, "shares or cash were created or destroyed"
assert s["shares"] == 0 and s["cash"] == 300, "the seller should have sold all 3 for 300"
assert a["shares"] + b["shares"] == 3, "the buyers should own exactly the 3 shares sold"

# Test 2: nobody selling -> nothing trades
c = make("C", 1000, 0)
result = match_orders([(c, "buy", 5)], 100, random.Random(1))
assert result == (5, 0, 0), f"expected nothing traded - got {result}"
assert c["shares"] == 0 and c["cash"] == 1000, "C should be unchanged"

# Test 3: invalid orders are rejected and change nothing
d = make("D", 100, 0)
result = match_orders([(d, "buy", 5), (d, "sell", 1), (d, "buy", -2)], 100, random.Random(1))
assert result == (0, 0, 0), f"all three orders should be rejected - got {result}"
assert d["shares"] == 0 and d["cash"] == 100, "D should be unchanged"

print("TEST PASSED: trades need a buyer and a seller; shares and cash are conserved")