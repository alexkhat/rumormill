# RumorMill - market rules: every trade has a buyer AND a seller


def show_trader(investor):
    print(f"  {investor['name']}: cash {investor['cash']}, shares {investor['shares']}")


def net_worth(investor, price):
    """Cash plus the value of shares at the given price."""
    return investor["cash"] + investor["shares"] * price


def decide(trader, price):
    """Random decision using this trader's OWN random generator. Returns (action, amount)."""
    rng = trader["rng"]
    action = rng.choice(["buy", "sell", "hold"])
    amount = rng.randint(1, 5)
    return action, amount


def check_order(trader, action, amount, price):
    """Is this order allowed? Returns None if it is, or the reason it's rejected."""
    if amount <= 0:
        return f"tried to {action} {amount} shares (amount must be positive)"
    if action == "buy" and trader["cash"] < price * amount:
        return f"needs {price * amount} cash to buy {amount} but only has {trader['cash']}"
    if action == "sell" and trader["shares"] < amount:
        return f"tried to sell {amount} shares but only has {trader['shares']}"
    return None


def fill_side(orders, volume):
    """Fill orders one by one until `volume` shares are used up.
    Returns a list of (trader, wanted, filled)."""
    fills = []
    left = volume
    for trader, wanted in orders:
        filled = min(wanted, left)
        left -= filled
        fills.append((trader, wanted, filled))
    return fills


def match_orders(orders, price, rng):
    """Match buy orders with sell orders at today's price.

    orders: a list of (trader, action, amount), where action is "buy" or "sell".
    Shares only ever move from a seller to a buyer, and cash the other way,
    so the totals never change.
    Returns (buy_wanted, sell_wanted, volume): shares wanted, shares offered, shares traded."""
    buys = []
    sells = []
    for trader, action, amount in orders:
        reason = check_order(trader, action, amount, price)
        if reason:
            print(f"REJECTED: {trader['name']} {reason}.")
        elif action == "buy":
            buys.append((trader, amount))
        elif action == "sell":
            sells.append((trader, amount))

    buy_wanted = sum(amount for _, amount in buys)
    sell_wanted = sum(amount for _, amount in sells)
    volume = min(buy_wanted, sell_wanted)  # can't trade more than both sides allow

    # When not everyone can be filled, a seeded shuffle decides who goes first: fair AND repeatable
    rng.shuffle(buys)
    rng.shuffle(sells)

    for trader, wanted, filled in fill_side(buys, volume):
        trader["cash"] -= filled * price
        trader["shares"] += filled
        if filled == wanted:
            print(f"{trader['name']} bought {filled} shares at {price}.")
        elif filled == 0:
            print(f"{trader['name']} wanted {wanted} shares but nobody was selling.")
        else:
            print(f"{trader['name']} wanted {wanted} shares but only got {filled} at {price}.")

    for trader, wanted, filled in fill_side(sells, volume):
        trader["cash"] += filled * price
        trader["shares"] -= filled
        if filled == wanted:
            print(f"{trader['name']} sold {filled} shares at {price}.")
        elif filled == 0:
            print(f"{trader['name']} wanted to sell {wanted} shares but nobody was buying.")
        else:
            print(f"{trader['name']} wanted to sell {wanted} shares but only sold {filled} at {price}.")

    return buy_wanted, sell_wanted, volume