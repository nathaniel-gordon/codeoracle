"""Codebase RAG — python -m crag entry point.

Usage
-----
    python -m crag demo                         # index demo repo + sample queries
    python -m crag index --repo DIR [--out F]   # index a real repository
    python -m crag search [--index F] QUERY     # ranked code-chunk search
    python -m crag ask    [--index F] QUESTION  # cited Q&A with file:line refs
    python -m crag map    [--index F]           # repository structure overview
"""
from __future__ import annotations

import argparse
from pathlib import Path

from .demo_repo import write_demo_repo
from .engine import CodeIndex

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "output"


def cmd_demo(args: argparse.Namespace) -> None:
    OUT.mkdir(exist_ok=True)
    repo = OUT / "demo_repo"
    n = write_demo_repo(repo)
    print(f"[1/3] Demo repo ({n} files) → {repo}")
    ci = CodeIndex(str(repo))
    print(f"[2/3] Indexed: {ci.build()}")
    ci.save(OUT / "code.index")
    print("[3/3] Sample queries:\n")
    for q in [
        "how are retries and idempotency handled when charging a card",
        "webhook signature verification",
        "what invariant does the ledger enforce",
    ]:
        print(ci.ask(q, use_llm=not args.no_llm))
        print("-" * 72)
    print(ci.repo_map())


def cmd_index(args: argparse.Namespace) -> None:
    ci = CodeIndex(args.repo)
    print(ci.build())
    ci.save(args.out)
    print(f"index → {args.out}")


def cmd_search(args: argparse.Namespace) -> None:
    ci = CodeIndex.load(args.index)
    for cc, score in ci.search(args.query, k=args.k):
        print(f"{score:0.3f}  {cc.ref:<40} {cc.symbol} ({cc.kind})")


def cmd_ask(args: argparse.Namespace) -> None:
    ci = CodeIndex.load(args.index)
    print(ci.ask(args.question, use_llm=not args.no_llm))


def cmd_map(args: argparse.Namespace) -> None:
    print(CodeIndex.load(args.index).repo_map())


def main() -> None:
    p = argparse.ArgumentParser(description="Codebase RAG — microkernel + auto-discovered language plugins")
    p.add_argument("--no-llm", action="store_true", help="force offline mode")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("demo", help="index bundled demo repo and run sample queries")

    ix = sub.add_parser("index", help="index a source repository")
    ix.add_argument("--repo", required=True, help="path to repository root")
    ix.add_argument("--out", default=str(OUT / "code.index"), help="output index path")

    sr = sub.add_parser("search", help="ranked semantic code search")
    sr.add_argument("--index", default=str(OUT / "code.index"))
    sr.add_argument("query")
    sr.add_argument("-k", type=int, default=6)

    ak = sub.add_parser("ask", help="cited Q&A with file:line references")
    ak.add_argument("--index", default=str(OUT / "code.index"))
    ak.add_argument("question")

    mp = sub.add_parser("map", help="repository structure overview")
    mp.add_argument("--index", default=str(OUT / "code.index"))

    args = p.parse_args()
    dispatch = {
        "demo": cmd_demo,
        "index": cmd_index,
        "search": cmd_search,
        "ask": cmd_ask,
        "map": cmd_map,
    }
    dispatch[args.cmd](args)


if __name__ == "__main__":
    main()
