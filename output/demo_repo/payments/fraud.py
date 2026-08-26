"""Lightweight pre-authorization fraud screening."""

VELOCITY_LIMIT = 5          # max charges per card per hour
AMOUNT_LIMIT_CENTS = 500000  # single-charge ceiling


def screen(card_token, amount_cents, recent_charges):
    """Return (allowed, reason). Blocks over-limit amounts and velocity abuse.
    recent_charges is the list of timestamps for this card in the last hour."""
    if amount_cents > AMOUNT_LIMIT_CENTS:
        return False, "amount exceeds single-charge ceiling"
    if len(recent_charges) >= VELOCITY_LIMIT:
        return False, "velocity limit reached for card"
    return True, "ok"
