<div align="center">

# 🔮 CodeOracle

**Ask questions about any codebase. Get answers with exact file and line citations.**

[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![License](https://img.shields.io/badge/License-MIT-22c55e?style=for-the-badge)](LICENSE)
[![Tests](https://img.shields.io/badge/Tests-Passing-22c55e?style=for-the-badge&logo=pytest&logoColor=white)](tests/)
[![Domain](https://img.shields.io/badge/Domain-Code%20Intelligence-06b6d4?style=for-the-badge)](https://github.com/nathaniel-gordon/codeoracle)

<br/>

*AST-boundary symbol chunking + call-path graph tracing. Every answer comes with exact `file:line` citations — no hallucinated references.*

</div>

---

## 🧠 What Is This?

> **For non-technical readers:** Imagine being able to ask "where does this app check if you're logged in?" and getting back a precise, correct answer with the exact file and line number — not a guess, not a paragraph of possibilities. CodeOracle reads a codebase the way a senior engineer does: by understanding the *structure* of the code (functions, classes, dependencies) rather than just searching for keywords.

Most code Q&A tools chunk source files by token count the same way you'd chunk a PDF. CodeOracle works differently — it parses every file into its actual code structure (an AST), extracts each function and class as a complete, self-contained unit, builds a cross-file dependency graph, and answers questions by locating the precise symbols that matter — with the exact line numbers attached.

---

## ⚙️ How It Works

```
📂 Repository Source (.py files)
         │
         ▼
🌳 AST Symbol Chunker
   Every class, function, and method extracted
   as a complete, unbroken unit — with decorators,
   signatures, docstrings, and parent class context
         │
         ▼
🗂️ In-Memory Symbol Index
   ├── Symbol signature + docstring + body
   ├── Parent class lineage
   └── Cross-file import dependency graph
         │
         ▼
🔍 Hybrid Search Engine
   ├── Dense semantic similarity (vector embeddings)
   └── BM25 over split identifiers
       (camelCase & snake_case → subwords)
         │
         ▼
💬 Cited Q&A Generator
   Synthesizes answers with exact file:line citations
```

---

## 💡 What Makes It Different?

| Standard RAG Approach | CodeOracle Approach |
|---|---|
| Chunks files by token count | Chunks by AST boundaries (never splits a function) |
| Searches raw text | Tokenizes identifiers (`parseJwtToken` → `parse`, `jwt`, `token`) |
| Returns similar paragraphs | Returns the exact symbol + its file:line location |
| No dependency awareness | Traces caller/callee relationships across files |

---

## 📺 Sample Session

```
Query: "Where is JWT authentication verified?"

Answer: JWT authentication is verified in auth/middleware.py at line 47,
inside JWTAuthMiddleware.verify_token(). The method decodes the token using
PyJWT, validates the exp and aud claims, and raises AuthenticationError on failure.

Citations:
  📌 auth/middleware.py:47   — JWTAuthMiddleware.verify_token()
  📌 auth/schemas.py:12      — TokenPayload dataclass (aud, sub, exp fields)
  📌 api/routes.py:83        — @require_auth decorator on protected endpoints
```

---

## 🚀 Getting Started

```bash
git clone https://github.com/nathaniel-gordon/codeoracle
cd codeoracle
pip install -e .
```

### Query a Repository

```bash
# Query the bundled demo repository
python -m cbe --repo output/demo_repo --query "Where is JWT authentication verified?"

# Interactive REPL session
python -m cbe --interactive
```

### Run Tests

```bash
pytest tests/ -v
```

---

## 📁 Project Structure

```
codeoracle/
├── cbe/
│   ├── ast_chunker.py      # AST symbol extraction & parent context
│   ├── identifier.py       # camelCase / snake_case subword tokenizer
│   ├── index.py            # In-memory symbol index + hybrid search
│   ├── call_graph.py       # Import dependency graph builder
│   ├── qa.py               # Cited Q&A synthesizer
│   └── __main__.py
└── tests/
```

---

<div align="center">

*Built by [Nathaniel Gordon](https://github.com/nathaniel-gordon)*

</div>
