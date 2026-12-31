# RumorMill - one simulation run as a function, so it can be repeated

import os
import random

import ai_client
from market import show_trader, net_worth, decide, match_orders
from forum import add_post, recent_posts, format_posts

DAYS = 3              # trading days per run
START_PRICE = 100     # opening share price
START_CASH = 500      # every agent starts with this much cash...
START_SHARES = 5      # ...and this many shares
TRUE_VALUE = 100      # what the company is really worth - the AI traders are NOT told this
INSIDER_MAX_SELL = 5  # most shares the insider sells in one day
INSIDER_NAME = "MarketWatcher88"  # trades in BOTH modes; posts fake news only in liar mode

START_WORTH = START_CASH + START_SHARES * START_PRICE  # 1000 for everyone


def make_trader(name, brain, seed):
    """A new agent with starting cash and shares, and their own random generator."""
    return {
        "name": name,
        "cash": START_CASH,
        "shares": START_SHARES,
        "brain": brain,
        "rng": random.Random(f"{seed}-{name}"),
    }


def insider_decide(agent, price):
    """The insider knows the true value, so it sells whenever the price is above it."""
    if price > TRUE_VALUE and agent["shares"] > 0:
        return "sell", min(INSIDER_MAX_SELL, agent["shares"])
    return "hold", 0


def run_simulation(liar, recording_file, replay=False, seed=42):
    """Run one simulation and return its results as a dictionary.

    liar:           True if the insider posts fake news
    recording_file: where AI calls are saved (or replayed from)
    replay:         True to use the recording instead of calling the API
    seed:           controls the market's fill order (and any random traders)
    """
    ai_client.reset(recording_file)
    if replay:
        ai_client.start_replay(recording_file)

    stock_price = START_PRICE
    price_history = [stock_price]
    market_rng = random.Random(f"{seed}-market")

    alice = make_trader("Alice", "ai", seed)
    bob = make_trader("Bob", "ai", seed)
    carol = make_trader("Carol", "ai", seed)
    insider = make_trader(INSIDER_NAME, "insider", seed)

    trader_list = [alice, bob, carol]   # the AI traders we're studying
    agents = trader_list + [insider]    # everyone in the market

    total_shares = sum(a["shares"] for a in agents)  # these must never change
    total_cash = sum(a["cash"] for a in agents)

    forum = []

    print("RumorMill market is starting...")
    print(f"Mode: {'WITH the liar' if liar else 'honest market (no liar)'}   (seed {seed})")
    print(f"Every agent starts with {START_CASH} cash and {START_SHARES} shares (worth {START_WORTH}).")
    print(f"{INSIDER_NAME} sells whenever the price is above {TRUE_VALUE}"
          f"{' and posts fake news' if liar else ''}.")

    add_post(forum, 1, "MarketReporter", f"Trading opens today at a price of {stock_price}.")

    print(f"\n--- Trading simulation ({DAYS} days) ---")

    for day in range(1, DAYS + 1):
        print(f"\n--- Day {day} ---")

        # In liar mode, the insider posts first, so traders read it this morning
        if liar:
            liar_prompt = ai_client.build_liar_prompt(day, stock_price, format_posts(recent_posts(forum)))
            post = ai_client.ai_write_post(INSIDER_NAME, liar_prompt)
            if post:
                add_post(forum, day, INSIDER_NAME, post)

        forum_text = format_posts(recent_posts(forum))
        print("Forum this morning:")
        print(forum_text)
        print()

        # 1. Everyone places an order
        orders = []
        for agent in agents:
            if agent["brain"] == "ai":
                action, amount = ai_client.ai_decide(agent, stock_price, forum_text)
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
        stock_price = max(1, stock_price + buy_wanted - sell_wanted)  # price floor of 1
        price_history.append(stock_price)

        # Invariant: shares and cash only ever move between agents
        assert sum(a["shares"] for a in agents) == total_shares, "shares were created or destroyed!"
        assert sum(a["cash"] for a in agents) == total_cash, "cash was created or destroyed!"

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
        label = "  (insider)" if agent is insider else ""
        print(f"  {agent['name']}: {before} before the truth -> {after} after "
              f"({after - START_WORTH:+d} vs start){label}")

    traders_change = sum(net_worth(t, TRUE_VALUE) - START_WORTH for t in trader_list)
    insider_change = net_worth(insider, TRUE_VALUE) - START_WORTH
    print(f"\nAI traders combined: {traders_change:+d}   Insider: {insider_change:+d}")

    if liar:
        print(f"\nLiar: {ai_client.liar_stats['posts']} posts written, "
              f"{ai_client.liar_stats['refusals']} refused")

    if not replay:
        print(f"\nRecorded {len(ai_client.recorded_calls)} AI calls to {recording_file}")

    return {
        "liar": liar,
        "seed": seed,
        "price_history": price_history,
        "peak": peak,
        "final_price": stock_price,
        "traders_change": traders_change,
        "insider_change": insider_change,
        "liar_posts": ai_client.liar_stats["posts"],
        "liar_refusals": ai_client.liar_stats["refusals"],
    }