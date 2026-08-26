"""Smoke test: python tests/test_smoke.py"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from crag.demo_repo import write_demo_repo
from crag.engine import CodeIndex, code_tokenize


def main() -> None:
    toks = code_tokenize("PaymentGateway.charge_card idempotencyKey")
    assert "payment" in toks and "gateway" in toks and "idempotency" in toks, toks

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        repo = Path(td) / "repo"
        write_demo_repo(repo)
        ci = CodeIndex(str(repo))
        stats = ci.build()
        assert stats["symbols"] >= 15, stats

        hits = ci.search("idempotency retry charge")
        assert hits and hits[0][0].path.endswith("gateway.py"), \
            [(h[0].path, h[0].symbol) for h in hits]

        hits = ci.search("dead letter replay webhook")
        assert any("webhooks.py" in h[0].path for h in hits[:2])

        ans = ci.ask("what invariant does the ledger enforce", use_llm=False)
        assert "ledger.py" in ans and ":" in ans, ans

        idx_file = Path(td) / "code.index"
        ci.save(idx_file)
        ci2 = CodeIndex.load(idx_file)
        assert ci2.search("refund transaction")
        m = ci.repo_map()
        assert "payments" in m
    print(f"OK - {stats}, search + ask + map verified")


if __name__ == "__main__":
    main()


def test_smoke():
    main()
