# Repository Guidelines

## Project Structure & Module Organization
This repository currently has no tracked source files or build metadata. When you add code, keep the layout explicit and predictable:
- `src/` for application code
- `tests/` or `test/` for automated tests
- `docs/` for reference material
- `assets/` for static files

Use feature-based subfolders when the codebase grows, for example `src/ingest/` or `src/transforms/`.

## Build, Test, and Development Commands
No build or test tooling is defined yet. Add project-specific commands to the root README or package manifest when they exist, and prefer simple, discoverable names such as:
- `make build` to compile or package the project
- `make test` to run the full test suite
- `make dev` to start a local development loop

If you introduce scripts, keep them reproducible and document required environment variables.

## Coding Style & Naming Conventions
Use the formatter and linter that match the chosen language, and keep their configuration in the repo root. Default to:
- 2 or 4 space indentation, consistent within a file
- `snake_case` for Python modules, `kebab-case` for shell scripts, `PascalCase` for types/classes
- descriptive names for functions and files, avoiding abbreviations

If a formatter exists, run it before committing.

## Testing Guidelines
Place tests close to the behavior they cover and name them clearly, such as `test_<feature>.py` or `<feature>.spec.ts`. Prefer deterministic tests that do not depend on network access or local state. If coverage tooling is added, keep the threshold documented and enforce it in CI.

## Commit & Pull Request Guidelines
No Git history is available in this workspace, so no commit convention can be inferred. Use short, imperative commit messages such as `add data validation` or `fix parser edge case`. Pull requests should include:
- a concise summary of the change
- the reason for the change
- validation steps or test results
- screenshots or sample output when UI or data output changes

## Security & Configuration Tips
Do not commit secrets, tokens, or machine-specific paths. Keep local overrides in ignored files such as `.env` or `.env.local`, and document any required configuration values in a checked-in example file.
