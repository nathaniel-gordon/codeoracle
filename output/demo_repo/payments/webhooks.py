"""Webhook dispatcher with HMAC signing and dead-letter queue."""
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
