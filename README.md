# CodeOracle — Codebase Intelligence with AST Symbol Chunking & Call-Path Tracing

CodeOracle is a repository intelligence platform that indexes codebases by structural AST boundaries rather than arbitrary token windows. It builds an in-memory symbol graph that preserves class definitions, function signatures, docstrings, and cross-file import paths, enabling precise code Q&A with exact `file:line` citations.

## How CodeOracle Works

```
Repository Source Code (.py)
         │
         ▼
[AST Symbol Chunker] ──► Extracts top-level classes, methods, and functions
         │
         ▼
[In-Memory Symbol Index] ──► Maps symbol signatures, docstrings, and call-paths
         │
         ▼
[Hybrid Search Engine] ──► Combines dense vector similarity + tokenized identifier BM25
         │
         ▼
[Cited Q&A Generator] ──► Synthesizes technical answers with line-exact citations
```

## Key Capabilities

- **AST Boundary Preservation**: Chunks are never split mid-statement; each symbol includes its parent class context and decorator metadata.
- **Identifier Tokenizer**: Splits camelCase and snake_case into subwords (e.g. `parseJwtToken` → `parse`, `jwt`, `token`) for robust keyword matching.
- **Call-Path Graph Resolution**: Discovers downstream callers and upstream dependencies when answering architecture questions.

## Usage

```bash
# Query the demo repository
python -m cbe --repo output/demo_repo --query "Where is JWT authentication verified?"

# Interactive REPL session
python -m cbe --interactive
```

## Testing

```bash
pytest tests/ -v
```
