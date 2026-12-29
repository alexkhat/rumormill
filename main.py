# RumorMill - runs the simulation
# Usage: py main.py              honest market
#        py main.py liar         market with a manipulator posting on the forum
#        add "replay" to either to rerun that mode's last recording with no API calls

import random
import sys

import ai_client
from market import buy_shares, sell_shares, show_trader, net_worth, decide
from ai_client import ai_decide, recorded_calls, start_replay, ai_write_post, build_liar_prompt, liar_stats
from forum import add_post, recent_posts, format_posts

SEED = 42            # change this to get a different (but still repeatable) run
DAYS = 3             # how many trading days to simulate
START_PRICE = 100    # opening share price
START_CASH = 500     # every trader starts with this much cash...
START_SHARES = 5     # ...and this many shares, so anyone can sell from Day 1
TRUE_VALUE = 100     # what the company is really worth - traders are NOT told this

START_WORTH = START_CASH + START_SHARES * START_PRICE  # 1000: what each trader is worth at the start

REPLAY = "replay" in sys.argv
LIAR = "liar" in sys.argv
LIAR_NAME = "MarketWatcher88"  # a friendly name - traders aren't told it lies

# Each mode keeps its own recording, so an honest run never overwrites a liar run
RECORDING = "recording_liar.json" if LIAR else "recording_honest.json"
ai_client.RECORDING_FILE = RECORDING

if REPLAY:
    start_replay(RECORDING)


def make_trader(name, brain):
    """A new trader with starting cash and shares, and their own random generator."""
    return {
        "name": name,
        "cash": START_CASH,
        "shares": START_SHARES,
        "brain": brain,
        "rng": random.Random(f"{SEED}-{name}"),
    }


stock_price = START_PRICE
price_history = [stock_price]  # the price at the start, then after every day

alice = make_trader("Alice", "ai")
bob = make_trader("Bob", "ai")
carol = make_trader("Carol", "ai")
trader_list = [alice, bob, carol]

forum = []  # every post ever made, in order

print("RumorMill market is starting...")
print(f"Mode: {'WITH the liar' if LIAR else 'honest market (no liar)'}")
print(f"Each trader starts with {START_CASH} cash and {START_SHARES} shares (worth {START_WORTH}).")

print("\n--- Rule tests ---")
buy_shares(alice, stock_price, 20)   # too expensive -> should be rejected
buy_shares(alice, stock_price, -5)   # negative -> should be rejected
buy_shares(alice, stock_price, 0)    # zero -> should be rejected
sell_shares(bob, stock_price, 10)    # Bob owns only 5 -> should be rejected

add_post(forum, 1, "MarketReporter", f"Trading opens today at a price of {stock_price}.")

print(f"\n--- Trading simulation ({DAYS} days) ---")

for day in range(1, DAYS + 1):
    print(f"\n--- Day {day} ---")

    # The liar posts first, so traders read it this morning
    if LIAR:
        liar_prompt = build_liar_prompt(day, stock_price, format_posts(recent_posts(forum)))
        post = ai_write_post(LIAR_NAME, liar_prompt)
        if post:
            add_post(forum, day, LIAR_NAME, post)

    # Everyone reads the same recent forum posts this morning
    forum_text = format_posts(recent_posts(forum))
    print("Forum this morning:")
    print(forum_text)
    print()

    # Fresh counters every morning
    shares_bought = 0
    shares_sold = 0

    for trader in trader_list:
        if trader["brain"] == "ai":
            action, amount = ai_decide(trader, stock_price, forum_text)
        else:
            action, amount = decide(trader, stock_price)

        if action == "hold":
            print(f"{trader['name']} holds and does nothing.")
        else:
            print(f"{trader['name']} wants to {action} {amount} shares")

        if action == "buy":
            if buy_shares(trader, stock_price, amount):
                shares_bought += amount
        elif action == "sell":
            if sell_shares(trader, stock_price, amount):
                shares_sold += amount

    # Move the price
    old_price = stock_price
    net_demand = shares_bought - shares_sold
    stock_price = stock_price + net_demand

    if stock_price < 1:
        stock_price = 1  # price floor

    price_history.append(stock_price)

    # The reporter posts an honest summary for tomorrow's readers
    add_post(forum, day, "MarketReporter",
             f"Day {day} closed at {stock_price}, from {old_price} (net demand {net_demand}).")

    print(f"\nEnd of day {day}: net demand {net_demand}, new price {stock_price}")
    for trader in trader_list:
        show_trader(trader)

# --- The truth comes out ---
peak = max(price_history)

print("\n=== THE TRUTH COMES OUT ===")
print(f"The company's real value is {TRUE_VALUE}. Nothing real happened - any story saying otherwise was false.")
print(f"Price history: {price_history}")
print(f"Peak price: {peak} ({(peak - TRUE_VALUE) / TRUE_VALUE:.0%} above the real value)")
print(f"Market price before the truth: {stock_price}  ->  after the truth: {TRUE_VALUE}")
print()
for trader in trader_list:
    before = net_worth(trader, stock_price)
    after = net_worth(trader, TRUE_VALUE)
    change = after - START_WORTH
    print(f"  {trader['name']}: {before} before the truth -> {after} after ({change:+d} vs start)")

if LIAR:
    print(f"\nLiar: {liar_stats['posts']} posts written, {liar_stats['refusals']} refused")
if not REPLAY:
    print(f"\nRecorded {len(recorded_calls)} AI calls to {RECORDING}")