# Contributing to scrape4ai

Thank you for your interest in contributing!

## Development Setup

```bash
git clone https://github.com/gitstq/scrape4ai.git
cd scrape4ai
pip install -e ".[dev]"
```

## Running Tests

```bash
pytest tests/ -v
```

## Code Style

We use `ruff` for linting and formatting:

```bash
ruff check .
ruff format .
```

## Commit Convention

We follow [Conventional Commits](https://www.conventionalcommits.org/):

- `feat:` New feature
- `fix:` Bug fix
- `docs:` Documentation changes
- `refactor:` Code refactoring
- `test:` Adding or updating tests
- `chore:` Maintenance tasks

## Pull Request Process

1. Fork the repository
2. Create a feature branch: `git checkout -b feat/my-feature`
3. Make your changes and add tests
4. Run the test suite: `pytest tests/ -v`
5. Commit with a clear message: `git commit -m "feat: add ..."`
6. Push and open a Pull Request

## Reporting Issues

Please report issues with:
- Python version
- scrape4ai version
- Operating system
- Minimal reproducible example
