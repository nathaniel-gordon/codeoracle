"""Payment gateway client with retry and idempotency support."""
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
