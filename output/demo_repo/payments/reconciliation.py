"""Nightly reconciliation between the ledger and gateway settlement files."""


def reconcile(ledger_balance_cents, settlement_total_cents, tolerance_cents=100):
    """Compare internal revenue balance against the processor settlement.
    Differences beyond tolerance open a discrepancy case for finance review."""
    diff = ledger_balance_cents - settlement_total_cents
    if abs(diff) <= tolerance_cents:
        return {"status": "matched", "diff_cents": diff}
    return {"status": "discrepancy", "diff_cents": diff,
            "action": "open finance case and freeze payout"}
