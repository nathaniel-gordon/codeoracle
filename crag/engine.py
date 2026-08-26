"""Code search engine: identifier-aware indexing, search, Q&A with file:line citations."""
from __future__ import annotations

import pickle
import re
from collections import defaultdict
from pathlib import Path

from .chunker import CodeChunk, chunk_repo
from .llm import get_llm
from .retrieval import Chunk, HybridIndex

_IDENT_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_CAMEL_RE = re.compile(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])")

CODE_STOP = {"self", "def", "class", "return", "import", "from", "the", "and", "for",
             "with", "not", "none", "true", "false", "this", "that", "int", "str"}


def code_tokenize(text: str) -> list[str]:
    """Split identifiers on snake_case and camelCase; keep both parts and whole."""
    out: list[str] = []
    for ident in _IDENT_RE.findall(text):
        lower = ident.lower()
        if lower not in CODE_STOP and len(lower) > 1:
            out.append(lower)
        parts = re.split(r"_+", _CAMEL_RE.sub("_", ident))
        for p in parts:
            p = p.lower()
            if p and p != lower and p not in CODE_STOP and len(p) > 1:
                out.append(p)
    return out


class CodeIndex:
    def __init__(self, repo_root: str):
        self.repo_root = repo_root
        self.code_chunks: list[CodeChunk] = []
        self.index: HybridIndex | None = None

    def build(self) -> dict:
        self.code_chunks = chunk_repo(self.repo_root)
        if not self.code_chunks:
            raise FileNotFoundError(f"no source files found under {self.repo_root}")
        wrapped = [Chunk(cc.path, i, f"{cc.symbol} {cc.kind}\n{cc.text}",
                         {"ref": cc.ref, "symbol": cc.symbol, "kind": cc.kind})
                   for i, cc in enumerate(self.code_chunks)]
        self.index = HybridIndex(wrapped)
        # swap in the code-aware tokenizer (template default is prose-oriented)
        self.index.vectorizer.tokenizer = code_tokenize
        from sklearn.feature_extraction.text import TfidfVectorizer
        self.index.vectorizer = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True,
                                                tokenizer=code_tokenize, token_pattern=None)
        self.index.matrix = self.index.vectorizer.fit_transform([c.text for c in wrapped])
        from .retrieval import BM25
        self.index.bm25 = BM25([code_tokenize(c.text) for c in wrapped])
        files = {cc.path for cc in self.code_chunks}
        return {"files": len(files), "symbols": len(self.code_chunks)}

    def search(self, query: str, k: int = 6) -> list[tuple[CodeChunk, float]]:
        assert self.index is not None, "call build() first"
        hits = self.index.search(query, k=k)
        return [(self.code_chunks[c.chunk_id], s) for c, s in hits]

    def ask(self, question: str, k: int = 5, use_llm: bool = True) -> str:
        hits = self.search(question, k=k)
        if not hits:
            return "No relevant code found."
        llm = get_llm() if use_llm else None
        if llm is not None:
            ctx = "\n\n".join(f"[{cc.ref}] {cc.symbol} ({cc.kind}):\n{cc.text[:1200]}"
                              for cc, _ in hits)
            out = llm.complete(
                f"Code context:\n{ctx}\n\nQuestion: {question}\n\n"
                "Answer concisely, citing locations as [path:line].",
                system="You are a precise codebase assistant.")
            if out:
                return out
        # offline: symbol summary + matching lines
        q_tokens = set(code_tokenize(question))
        lines_out = [f"Answer (offline extractive) — most relevant code for: {question}\n"]
        for cc, score in hits[:3]:
            doc = self._docline(cc)
            lines_out.append(f"* {cc.symbol} ({cc.kind}) at {cc.ref} [score {score:.3f}]")
            if doc:
                lines_out.append(f"    doc: {doc}")
            for i, ln in enumerate(cc.text.splitlines(), start=cc.start_line):
                if q_tokens & set(code_tokenize(ln)):
                    lines_out.append(f"    {cc.path}:{i}: {ln.strip()[:110]}")
                if len(lines_out) > 40:
                    break
        return "\n".join(lines_out)

    @staticmethod
    def _docline(cc: CodeChunk) -> str:
        m = re.search(r'"""(.+?)(?:"""|\n)', cc.text, re.DOTALL)
        return m.group(1).strip().splitlines()[0][:140] if m else ""

    def repo_map(self) -> str:
        by_dir: dict[str, int] = defaultdict(int)
        by_file: dict[str, list[str]] = defaultdict(list)
        for cc in self.code_chunks:
            top = cc.path.split("/")[0] if "/" in cc.path else "."
            by_dir[top] += cc.end_line - cc.start_line + 1
            if cc.kind in ("class", "function"):
                by_file[cc.path].append(cc.symbol)
        out = ["# Repository map", ""]
        for d, loc in sorted(by_dir.items(), key=lambda kv: -kv[1]):
            out.append(f"- `{d}/` ~{loc} indexed lines")
        out.append("")
        for f, syms in sorted(by_file.items()):
            out.append(f"- `{f}`: {', '.join(syms[:8])}")
        return "\n".join(out)

    def save(self, path: str | Path) -> None:
        Path(path).write_bytes(pickle.dumps(self))

    @staticmethod
    def load(path: str | Path) -> "CodeIndex":
        return pickle.loads(Path(path).read_bytes())
