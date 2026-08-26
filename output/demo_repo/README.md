# MiniPay Service
Small payment-processing service used as a demo corpus. Modules: gateway
(charging with retries + idempotency), ledger (double-entry bookkeeping),
fraud (pre-auth screening), webhooks (signed delivery + dead letters),
reconciliation (nightly settlement matching).
