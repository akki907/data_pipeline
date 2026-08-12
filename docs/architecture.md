# Architecture

The pipeline uses a small set of explicit components:

1. CSV discovery and loading
2. deterministic normalization and validation
3. DuckDB persistence
4. schema summarization
5. LLM-backed SQL generation
6. SQL safety checks
7. query execution and answer formatting

The implementation favors readable, testable functions over framework-heavy abstractions.

