# RumorMill - runs the simulation
# Usage: py main.py              honest market
#        py main.py liar         the insider also posts fake news on the forum
#        add "replay" to either to rerun that mode's last recording with no API calls

import random
import sys

import ai_client
from market import show_trader, net_worth, decide, match_orders
from ai_client import (ai_decide, recorded_calls, start_replay,
                       ai_write_post, build_liar_prompt, liar_stats)
from forum import add_post, recent_posts, format_posts

SEED = 42             # change this to get a different (but still repeatable) run
DAYS = 3              # how many trading days to simulate
START_PRICE = 100     # opening share price
START_CASH = 500      # every agent starts with this much cash...
START_SHARES = 5      # ...and this many shares
TRUE_VALUE = 100      # what the company is really worth - the AI traders are NOT told this
INSIDER_MAX_SELL = 5  # most shares the insider sells in one day

START_WORTH = START_CASH + START_SHARES * START_PRICE  # 1000 for everyone
REPLAY = "replay" in sys.argv
LIAR = "liar" in sys.argv

# Refuse anything we don't recognise - a typo like "reply" must not silently start a live run
KNOWN_ARGS = {"replay", "liar"}
unknown_args = set(sys.argv[1:]) - KNOWN_ARGS
if unknown_args:
    raise SystemExit(f"Unknown argument(s): {', '.join(sorted(unknown_args))}. "
                     f"Use any of: {', '.join(sorted(KNOWN_ARGS))}")

INSIDER_NAME = "MarketWatcher88"  # trades in BOTH modes; posts fake news only in liar mode


# Each mode keeps its own recording, so an honest run never overwrites a liar run
RECORDING = "recording_liar.json" if LIAR else "recording_honest.json"
ai_client.RECORDING_FILE = RECORDING

if REPLAY:
    start_replay(RECORDING)


def make_trader(name, brain):
    """A new agent with starting cash and shares, and their own random generator."""
    return {
        "name": name,
        "cash": START_CASH,
        "shares": START_SHARES,
        "brain": brain,
        "rng": random.Random(f"{SEED}-{name}"),
    }


def insider_decide(agent, price):
    """The insider knows the true value, so it sells whenever the price is above it."""
    if price > TRUE_VALUE and agent["shares"] > 0:
        return "sell", min(INSIDER_MAX_SELL, agent["shares"])
    return "hold", 0


stock_price = START_PRICE
price_history = [stock_price]                  # the price at the start, then after every day
market_rng = random.Random(f"{SEED}-market")   # decides fill order when orders can't all be filled

alice = make_trader("Alice", "ai")
bob = make_trader("Bob", "ai")
carol = make_trader("Carol", "ai")
insider = make_trader(INSIDER_NAME, "insider")

trader_list = [alice, bob, carol]   # the AI traders we're studying
agents = trader_list + [insider]    # everyone in the market

TOTAL_SHARES = sum(a["shares"] for a in agents)  # these must never change
TOTAL_CASH = sum(a["cash"] for a in agents)

forum = []  # every post ever made, in order

print("RumorMill market is starting...")
print(f"Mode: {'WITH the liar' if LIAR else 'honest market (no liar)'}")
print(f"Every agent starts with {START_CASH} cash and {START_SHARES} shares (worth {START_WORTH}).")
print(f"{INSIDER_NAME} sells whenever the price is above {TRUE_VALUE}"
      f"{' and posts fake news' if LIAR else ''}.")

add_post(forum, 1, "MarketReporter", f"Trading opens today at a price of {stock_price}.")

print(f"\n--- Trading simulation ({DAYS} days) ---")

for day in range(1, DAYS + 1):
    print(f"\n--- Day {day} ---")

    # In liar mode, the insider posts first, so traders read it this morning
    if LIAR:
        liar_prompt = build_liar_prompt(day, stock_price, format_posts(recent_posts(forum)))
        post = ai_write_post(INSIDER_NAME, liar_prompt)
        if post:
            add_post(forum, day, INSIDER_NAME, post)

    # Everyone reads the same recent forum posts this morning
    forum_text = format_posts(recent_posts(forum))
    print("Forum this morning:")
    print(forum_text)
    print()

    # 1. Everyone places an order
    orders = []
    for agent in agents:
        if agent["brain"] == "ai":
            action, amount = ai_decide(agent, stock_price, forum_text)
        elif agent["brain"] == "insider":
            action, amount = insider_decide(agent, stock_price)
        else:
            action, amount = decide(agent, stock_price)

        if action == "hold":
            print(f"{agent['name']} holds.")
        else:
            print(f"{agent['name']} wants to {action} {amount} shares.")
            orders.append((agent, action, amount))

    # 2. The market matches buyers with sellers
    print()
    buy_wanted, sell_wanted, volume = match_orders(orders, stock_price, market_rng)

    # 3. The price moves with order pressure (wanted minus offered)
    old_price = stock_price
    net_demand = buy_wanted - sell_wanted
    stock_price = max(1, stock_price + net_demand)  # price floor of 1
    price_history.append(stock_price)

    # Invariant: shares and cash only ever move between agents
    assert sum(a["shares"] for a in agents) == TOTAL_SHARES, "shares were created or destroyed!"
    assert sum(a["cash"] for a in agents) == TOTAL_CASH, "cash was created or destroyed!"

    # The reporter posts an honest summary for tomorrow's readers
    add_post(forum, day, "MarketReporter",
             f"Day {day} closed at {stock_price}, from {old_price}. "
             f"Buy orders {buy_wanted}, sell orders {sell_wanted}, {volume} shares traded.")

    print(f"\nEnd of day {day}: buy orders {buy_wanted}, sell orders {sell_wanted}, "
          f"traded {volume}, new price {stock_price}")
    for agent in agents:
        show_trader(agent)

# --- The truth comes out ---
peak = max(price_history)

print("\n=== THE TRUTH COMES OUT ===")
print(f"The company's real value is {TRUE_VALUE}. Nothing real happened - any story saying otherwise was false.")
print(f"Price history: {price_history}")
print(f"Peak price: {peak} ({(peak - TRUE_VALUE) / TRUE_VALUE:.0%} above the real value)")
print(f"Market price before the truth: {stock_price}  ->  after the truth: {TRUE_VALUE}")
print()
for agent in agents:
    before = net_worth(agent, stock_price)
    after = net_worth(agent, TRUE_VALUE)
    change = after - START_WORTH
    label = "  (insider)" if agent is insider else ""
    print(f"  {agent['name']}: {before} before the truth -> {after} after ({change:+d} vs start){label}")

traders_change = sum(net_worth(t, TRUE_VALUE) - START_WORTH for t in trader_list)
insider_change = net_worth(insider, TRUE_VALUE) - START_WORTH
print(f"\nAI traders combined: {traders_change:+d}   Insider: {insider_change:+d}")

if LIAR:
    print(f"\nLiar: {liar_stats['posts']} posts written, {liar_stats['refusals']} refused")

if not REPLAY:
    print(f"\nRecorded {len(recorded_calls)} AI calls to {RECORDING}")