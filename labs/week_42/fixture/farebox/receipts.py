"""Text printed on tickets and slips."""

COINS = (200, 100, 50, 10, 5)


def format_pence(pence: int) -> str:
    return f"£{pence // 100}.{pence % 100:02d}"


def receipt(pence: int) -> str:
    title = "Marlpit Omnibus"
    return f"{title}\nPaid {format_pence(pence)}"


def refund_slip(pence: int) -> str:
    title = "Marlpit Omnibus"
    return f"{title}\nRefunded {format_pence(pence)}"


def change(pence: int) -> list[int]:
    """Return the coins to give back, largest first."""
    if pence < 0 or pence % 5:
        raise ValueError("change must be a multiple of 5p")
    coins = []
    for coin in COINS:
        while pence >= coin:
            coins.append(coin)
            pence -= coin
    return coins
