"""Symbol-aware source chunking: Python via ast, other languages via regex."""
from __future__ import annotations

import ast
import re
from dataclasses import dataclass
from pathlib import Path

CODE_EXTS = {".py", ".js", ".ts", ".jsx", ".tsx", ".java", ".go", ".rb", ".cs", ".rs",
             ".c", ".cpp", ".h", ".php", ".kt", ".swift", ".md", ".txt"}
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build",
             ".idea", ".vscode", "output", ".pytest_cache", "target"}

_FUNC_RE = re.compile(
    r"^\s*(?:export\s+)?(?:public|private|protected|static|async|final|def|func|fn)?\s*"
    r"(?:function\s+|def\s+|func\s+|fn\s+)?"
    r"(?:class\s+(?P<cls>\w+)|(?P<fn>\w+)\s*(?:=\s*(?:async\s*)?\(|\([^)]*\)\s*(?:->|\{|:)))",
    re.MULTILINE)

MAX_CHUNK_LINES = 90


@dataclass
class CodeChunk:
    path: str
    symbol: str
    kind: str          # function | class | method | block | doc
    start_line: int
    end_line: int
    text: str

    @property
    def ref(self) -> str:
        return f"{self.path}:{self.start_line}"


def _python_chunks(path: Path, rel: str, source: str) -> list[CodeChunk]:
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return _generic_chunks(rel, source)

    lines = source.splitlines()
    chunks: list[CodeChunk] = []
    covered: set[int] = set()

    def add(node: ast.AST, symbol: str, kind: str) -> None:
        start = node.lineno
        end = getattr(node, "end_lineno", node.lineno)

        end = min(end, start + MAX_CHUNK_LINES)

        text = "\n".join(lines[start - 1:end])

        chunks.append(
            CodeChunk(
                rel,
                symbol,
                kind,
                start,
                end,
                text,
            )
        )

        covered.update(range(start, end + 1))

    def visit_body(
        body: list[ast.stmt],
        scope: list[str],
        parents: list[ast.AST],
    ) -> None:
        for node in body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                symbol = ".".join([*scope, node.name])

                kind = (
                    "method"
                    if any(
                        isinstance(parent, ast.ClassDef)
                        for parent in parents
                    )
                    else "function"
                )

                add(node, symbol, kind)

                visit_body(
                    node.body,
                    [*scope, node.name],
                    [*parents, node],
                )

            elif isinstance(node, ast.ClassDef):
                symbol = ".".join([*scope, node.name])

                header_end = (
                    node.body[0].lineno - 1
                    if node.body
                    else node.lineno
                )

                head = "\n".join(
                    lines[node.lineno - 1:header_end]
                )

                doc = ast.get_docstring(node) or ""

                class_end = getattr(
                    node,
                    "end_lineno",
                    node.lineno,
                )

                chunks.append(
                    CodeChunk(
                        rel,
                        symbol,
                        "class",
                        node.lineno,
                        class_end,
                        f"{head}\n{doc}".strip(),
                    )
                )

                covered.update(
                    range(node.lineno, class_end + 1)
                )

                visit_body(
                    node.body,
                    [*scope, node.name],
                    [*parents, node],
                )

    visit_body(tree.body, [], [])

    module_lines = [
        i + 1
        for i, ln in enumerate(lines)
        if ln.strip() and (i + 1) not in covered
    ]

    if module_lines:
        text = "\n".join(
            lines[i - 1]
            for i in module_lines[:MAX_CHUNK_LINES]
        )

        chunks.append(
            CodeChunk(
                rel,
                Path(rel).stem + " (module level)",
                "block",
                module_lines[0],
                module_lines[-1],
                text,
            )
        )

    return chunks


def _generic_chunks(rel: str, source: str) -> list[CodeChunk]:
    lines = source.splitlines()
    marks = [(m.start(), (m.group("cls") or m.group("fn") or "block"),
              "class" if m.group("cls") else "function")
             for m in _FUNC_RE.finditer(source)]
    if not marks:
        chunks = []
        for i in range(0, len(lines), 60):
            seg = lines[i:i + 60]
            chunks.append(CodeChunk(rel, f"{Path(rel).stem}[{i + 1}]", "block",
                                    i + 1, i + len(seg), "\n".join(seg)))
        return chunks
    line_of = [source.count("\n", 0, pos) + 1 for pos, _, _ in marks]
    chunks = []
    for idx, ((_, name, kind), start) in enumerate(zip(marks, line_of)):
        end = (line_of[idx + 1] - 1) if idx + 1 < len(line_of) else len(lines)
        end = min(end, start + MAX_CHUNK_LINES)
        chunks.append(CodeChunk(rel, name, kind, start, end,
                                "\n".join(lines[start - 1:end])))
    return chunks


def chunk_repo(root: str | Path) -> list[CodeChunk]:
    root = Path(root)
    chunks: list[CodeChunk] = []
    for f in sorted(root.rglob("*")):
        if not f.is_file() or f.suffix.lower() not in CODE_EXTS:
            continue
        if any(part in SKIP_DIRS for part in f.relative_to(root).parts):
            continue
        try:
            source = f.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        rel = str(f.relative_to(root)).replace("\\", "/")
        if f.suffix == ".py":
            chunks.extend(_python_chunks(f, rel, source))
        elif f.suffix in (".md", ".txt"):
            for i, seg_start in enumerate(range(0, len(source.splitlines()), 50)):
                seg = source.splitlines()[seg_start:seg_start + 50]
                if seg:
                    chunks.append(CodeChunk(rel, f"{f.stem} (doc {i + 1})", "doc",
                                            seg_start + 1, seg_start + len(seg), "\n".join(seg)))
        else:
            chunks.extend(_generic_chunks(rel, source))
    return chunks
