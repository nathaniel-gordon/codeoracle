"""Bundled demo repository: a small payment-processing service (realistic Python)."""
from __future__ import annotations

from pathlib import Path

FILES = {
    "payments/gateway.py": '''"""Payment gateway client with retry and idempotency support."""
import time
import uuid


class GatewayError(Exception):
    """Raised when the upstream gateway rejects or times out a charge."""


class PaymentGateway:
    """Wraps the upstream card processor. Retries transient failures with
    exponential backoff and attaches an idempotency key to every charge so
    a retried request can never double-charge a customer."""

    def __init__(self, api_key, max_retries=3, base_delay=0.5):
        self.api_key = api_key
        self.max_retries = max_retries
        self.base_delay = base_delay

    def charge(self, amount_cents, currency, card_token):
        """Charge a card. Returns a transaction id, raises GatewayError on failure."""
        idempotency_key = str(uuid.uuid4())
        for attempt in range(self.max_retries + 1):
            try:
                return self._post("/v1/charges", {
                    "amount": amount_cents, "currency": currency,
                    "source": card_token, "idempotency_key": idempotency_key})
            except TimeoutError:
                if attempt == self.max_retries:
                    raise GatewayError("gateway timeout after retries")
                time.sleep(self.base_delay * 2 ** attempt)

    def refund(self, transaction_id, amount_cents=None):
        """Refund a transaction fully, or partially when amount_cents is given."""
        payload = {"transaction": transaction_id}
        if amount_cents is not None:
            payload["amount"] = amount_cents
        return self._post("/v1/refunds", payload)

    def _post(self, path, payload):
        raise NotImplementedError("wire up an HTTP client in production")
''',
    "payments/ledger.py": '''"""Double-entry ledger for recording payment movements."""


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
''',
    "payments/fraud.py": '''"""Lightweight pre-authorization fraud screening."""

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
''',
    "payments/webhooks.py": '''"""Webhook dispatcher with HMAC signing and dead-letter queue."""
import hashlib
import hmac
import json


def sign_payload(secret, payload):
    """HMAC-SHA256 signature so receivers can verify webhook authenticity."""
    body = json.dumps(payload, sort_keys=True).encode()
    return hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()


class WebhookDispatcher:
    """Delivers events to subscriber URLs. Failed deliveries are retried
    3 times, then parked in the dead-letter queue for manual replay."""

    def __init__(self, secret):
        self.secret = secret
        self.dead_letters = []

    def dispatch(self, url, event):
        signature = sign_payload(self.secret, event)
        for attempt in range(3):
            if self._deliver(url, event, signature):
                return True
        self.dead_letters.append((url, event))
        return False

    def replay_dead_letters(self):
        """Re-attempt every parked delivery; keep the ones that fail again."""
        parked, self.dead_letters = self.dead_letters, []
        return [self.dispatch(url, event) for url, event in parked]

    def _deliver(self, url, event, signature):
        return False  # network layer injected in production
''',
    "payments/reconciliation.py": '''"""Nightly reconciliation between the ledger and gateway settlement files."""


def reconcile(ledger_balance_cents, settlement_total_cents, tolerance_cents=100):
    """Compare internal revenue balance against the processor settlement.
    Differences beyond tolerance open a discrepancy case for finance review."""
    diff = ledger_balance_cents - settlement_total_cents
    if abs(diff) <= tolerance_cents:
        return {"status": "matched", "diff_cents": diff}
    return {"status": "discrepancy", "diff_cents": diff,
            "action": "open finance case and freeze payout"}
''',
    "README.md": """# MiniPay Service
Small payment-processing service used as a demo corpus. Modules: gateway
(charging with retries + idempotency), ledger (double-entry bookkeeping),
fraud (pre-auth screening), webhooks (signed delivery + dead letters),
reconciliation (nightly settlement matching).
""",
}


def write_demo_repo(dest: Path) -> int:
    for rel, content in FILES.items():
        p = dest / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
    return len(FILES)
