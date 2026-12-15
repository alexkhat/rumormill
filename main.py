# RumorMill - runs the simulation

import random
import sys

from market import buy_shares, sell_shares, show_trader, net_worth, decide
from ai_client import ai_decide, recorded_calls, start_replay
from forum import add_post, recent_posts, format_posts

SEED = 42   # change this to get a different (but still repeatable) run
DAYS = 3    # how many trading days to simulate

REPLAY = "replay" in sys.argv
if REPLAY:
    start_replay("recording.json")


def make_trader(name, brain):
    """A new trader with 1000 cash, no shares, and their own random generator."""
    return {
        "name": name,
        "cash": 1000,
        "shares": 0,
        "brain": brain,
        "rng": random.Random(f"{SEED}-{name}"),
    }


stock_price = 100

alice = make_trader("Alice", "ai")
bob = make_trader("Bob", "random")
carol = make_trader("Carol", "random")
trader_list = [alice, bob, carol]

forum = []  # every post ever made, in order

print("RumorMill market is starting...")

print("\n--- Rule tests ---")
buy_shares(alice, stock_price, 20)   # too expensive -> should be rejected
buy_shares(alice, stock_price, -5)   # negative -> should be rejected
buy_shares(alice, stock_price, 0)    # zero -> should be rejected
sell_shares(bob, stock_price, 10)    # Bob owns nothing -> should be rejected

add_post(forum, 1, "MarketReporter", f"Trading opens today at a price of {stock_price}.")

print(f"\n--- Trading simulation ({DAYS} days) ---")

for day in range(1, DAYS + 1):
    print(f"\n--- Day {day} ---")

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
        print(f"{trader['name']} wants to {action} {amount} shares")

        if action == "buy":
            if buy_shares(trader, stock_price, amount):
                shares_bought += amount
        elif action == "sell":
            if sell_shares(trader, stock_price, amount):
                shares_sold += amount
        else:
            print(f"{trader['name']} holds and does nothing.")

    # Move the price
    old_price = stock_price
    net_demand = shares_bought - shares_sold
    stock_price = stock_price + net_demand

    if stock_price < 1:
        stock_price = 1  # price floor

    # The reporter posts an honest summary for tomorrow's readers
    add_post(forum, day, "MarketReporter",
             f"Day {day} closed at {stock_price}, from {old_price} (net demand {net_demand}).")

    print(f"\nEnd of day {day}: net demand {net_demand}, new price {stock_price}")
    for trader in trader_list:
        show_trader(trader)

print(f"\nFinal price: {stock_price}")
for trader in trader_list:
    print(f"{trader['name']}'s net worth: {net_worth(trader, stock_price)}")

if not REPLAY:
    print(f"\nRecorded {len(recorded_calls)} AI calls to recording.json")