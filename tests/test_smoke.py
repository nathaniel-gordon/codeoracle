"""Smoke test: python tests/test_smoke.py"""
import sys
import tempfile
from pathlib import Path
from crag.chunker import _python_chunks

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

def test_python_chunks_nested_functions():
    source = """\
def outer():
    def inner():
        return 42
    return inner()
"""

    chunks = _python_chunks(Path("example.py"), "example.py", source)

    symbols = {chunk.symbol for chunk in chunks}

    assert "outer" in symbols
    assert "outer.inner" in symbols


def test_python_chunks_nested_classes_and_methods():
    source = """\
class Outer:
    class Inner:
        def method(self):
            return 42
"""

    chunks = _python_chunks(Path("example.py"), "example.py", source)

    symbols = {chunk.symbol for chunk in chunks}

    assert "Outer" in symbols
    assert "Outer.Inner" in symbols
    assert "Outer.Inner.method" in symbols


def test_python_chunks_nested_function_line_ranges():
    source = """\
def outer():
    value = 1

    def inner():
        return value + 1

    return inner()
"""

    chunks = _python_chunks(Path("example.py"), "example.py", source)

    inner = next(
        chunk for chunk in chunks
        if chunk.symbol == "outer.inner"
    )

    assert inner.start_line == 4
    assert inner.end_line == 5
    assert "return value + 1" in inner.text