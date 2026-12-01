# AGENTS

Eden is a static site generator written in Python. Read `docs/manual.md` before
changing anything. It describes the content model and how sites are configured
and built. Do not update `docs/manual.md` directly. Instead, suggest how to
update it when a change affects what it describes.

Site authors never write Python. Do not add features that require it.

The view layer, asset bundling, and URL patterns come from Helios, and the CLI
and test libraries come from Luna. Read their source rather than guessing at
their APIs.

## Commands

- `just test`: Run the test suite.
- `just lint`: Run Ruff for formatting & linting.
- `just check`: Run Ty for type checking.

## Workflow

CI runs the tests, linter, and type checker on every pull request.
