"""Double-entry ledger for recording payment movements."""


class LedgerEntry:
    def __init__(self, account, debit, credit, ref):
        self.account = account
        self.debit = debit
        self.credit = credit
        self.ref = ref


class Ledger:
    """Append-only double-entry ledger. Every charge writes two entries
    (debit customer_receivable, credit revenue) and the invariant
    sum(debits) == sum(credits) is checked on every append."""

    def __init__(self):
        self.entries = []

    def record_charge(self, amount_cents, txn_id):
        self.entries.append(LedgerEntry("customer_receivable", amount_cents, 0, txn_id))
        self.entries.append(LedgerEntry("revenue", 0, amount_cents, txn_id))
        self._check_invariant()

    def record_refund(self, amount_cents, txn_id):
        self.entries.append(LedgerEntry("revenue", amount_cents, 0, txn_id))
        self.entries.append(LedgerEntry("customer_receivable", 0, amount_cents, txn_id))
        self._check_invariant()

    def balance(self, account):
        return sum(e.debit - e.credit for e in self.entries if e.account == account)

    def _check_invariant(self):
        debits = sum(e.debit for e in self.entries)
        credits = sum(e.credit for e in self.entries)
        if debits != credits:
            raise RuntimeError("ledger out of balance")
