# CodeOracle — Codebase Intelligence & RAG Search

> Ask your codebase questions in plain English. CodeOracle indexes a repository's source files, builds a hybrid BM25 + semantic retrieval layer over code chunks, and answers architecture questions, traces call paths, explains modules, and surfaces relevant snippets.

## What CodeOracle Does

- **Source indexing** — language-aware chunking (Python, JS, Go, Java) by function/class
- **Hybrid retrieval** — BM25 keyword + TF-IDF cosine fusion with reciprocal-rank reranking
- **Code Q&A** — answers "where is X handled?", "how does Y work?", "what calls Z?"
- **Call-path tracing** — follows imports and function references across files
- **Explanation mode** — summarizes modules and their responsibilities in plain English

## Architecture

```
Source Repository
    └─> LanguageChunker     (AST-aware code chunking)
    └─> HybridIndex         (BM25 + TF-IDF cosine)
    └─> RRFRanker           (reciprocal-rank fusion)
    └─> QueryDispatcher     (question routing + answer synthesis)
    └─> MicrokernelCore     (plugin-based module registry)
```

## Quickstart

```bash
python -m crag index --path ./my_repo    # index a repo
python -m crag query "where is auth handled?"
python -m crag demo                      # demo on synthetic codebase
```

## Test

```bash
python tests/test_smoke.py
```

---

## 👤 Author & Contact

- **Author**: Nathaniel Gordon
- **Role**: Senior AI & Machine Learning Engineer
- **GitHub**: [github.com/nathaniel-gordon](https://github.com/nathaniel-gordon)
- **Portfolio / Upwork**: [upwork.com/freelancers/~015fe5a704f8943797](https://www.upwork.com/freelancers/~015fe5a704f8943797)
- **Email**: nathanielgordon346@gmail.com
- **Location**: Tallahassee, FL, USA
