# Contributing to Researchbooks

For a bug, open a GitHub issue with the commit, Python version, command,
expected result and a small fictional book that reproduces the problem.
For sensitive reports, follow the [security policy](SECURITY.md).

Use Python 3.11+ and [uv](https://docs.astral.sh/uv/). From the repository root run

```sh
uv sync --locked
uv run pytest
uv run ruff check
uv run ruff format --check
uv build
```

Include a regression test for behavior changes. Check both human-readable
and JSON output. If a format changes, explain what happens to existing
books and update the [guide](docs/guide.md) and [skill](skills/researchbooks/SKILL.md).
Use synthetic data and keep personal research out of pull requests.
