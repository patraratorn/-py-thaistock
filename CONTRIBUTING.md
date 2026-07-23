# Contributing to py-thaistock

Thank you for your interest in contributing! 🎉

This document will guide you through the contribution process.

## Code of Conduct

This project follows a [Code of Conduct](CODE_OF_CONDUCT.md). By participating, you agree to uphold it.

## Getting Started

### Prerequisites

- Python 3.10+
- Git

### Setup

```bash
# Clone the repo
git clone https://github.com/pythaistock/py-thaistock.git
cd py-thaistock

# Create a virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install in development mode with dev dependencies
pip install -e ".[dev]"

# Install pre-commit hooks
pre-commit install
```

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=py_thaistock --cov-report=term-missing

# Run specific test file
pytest tests/test_market/test_listings.py -v
```

### Code Quality

```bash
# Lint
ruff check py_thaistock/

# Format
ruff format py_thaistock/

# Type check
mypy py_thaistock/
```

## How to Contribute

### Reporting Bugs

1. Search existing issues to avoid duplicates
2. Use the bug report template
3. Include: Python version, OS, reproduction steps, error message

### Suggesting Features

1. Check if the feature aligns with the project's scope
2. Open an issue with the feature request template
3. Describe the use case and expected behavior

### Pull Requests

1. **Fork the repo** and create a branch from `main`
2. **Make your changes** — keep them focused and small
3. **Add tests** for new functionality
4. **Run tests** — everything must pass
5. **Run lint + type check** — must be clean
6. **Update docs** if you change the public API
7. **Write good commit messages** — describe what and why
8. **Open a PR** — fill in the template, link related issues

### Adding a New Data Source

The most impactful contributions are new data sources. Here's the pattern:

1. Create a new module under `py_thaistock/<domain>/<source_name>.py`
2. Implement a public function with this signature:
   ```python
   def get_xxx(session: Session, ..., raw: bool = False) -> pd.DataFrame | list[dict]:
   ```
3. Add a method to the corresponding `__init__.py` class
4. Add caching with `@cache_result(ttl=...)` decorator
5. Add retry with `@retry_on_failure()` decorator
6. Write tests with VCR cassettes

See `py_thaistock/market/listings.py` for a complete reference implementation.

### Style Guide

- **Python**: Follow PEP 8 (enforced by Ruff)
- **Docstrings**: Google style
- **Type hints**: Required on all public functions
- **Imports**: Organized by `ruff` (stdlib → third-party → local)
- **Line length**: 100 characters
- **Quotes**: Double quotes

## Project Structure

```
py_thaistock/
├── core/          # Infrastructure: client, session, exceptions
├── price/         # Quote and historical price data
├── market/        # Indices, listings, sectors, foreign flow
├── fundamental/   # Financial statements, ratios, profiles
├── dividend/      # Dividend data
├── corporate/     # Shareholders, insider trades
└── utils/         # Internal helpers
```

Each domain has a public class in `__init__.py` that users access via `ThaistockClient`.

## Review Process

Maintainers will review your PR within a week. We look for:

- ✅ Tests pass
- ✅ Lint + type check pass
- ✅ Public API follows existing patterns
- ✅ Documentation updated
- ✅ Changes are focused and small

## Recognition

All contributors are listed in README and our documentation. Significant contributors may be invited as project maintainers.

## Questions?

Open a discussion on GitHub or reach out to the maintainers.

---

**Happy contributing! 🚀**
