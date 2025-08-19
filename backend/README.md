# NFL Backend

FastAPI backend for the NFL Analysis Platform.

## Setup

```bash
# Install dependencies
uv sync --all-extras

# Run server
uv run uvicorn nfl_analyzer.api.main:app --reload
```

## API Documentation

When running, visit http://localhost:8000/api/docs for interactive API documentation.

## Testing

```bash
# Run tests
uv run pytest tests/

# Run with coverage
uv run pytest --cov=nfl_analyzer tests/
```

## Code Quality

```bash
# Format code
uv run black src tests

# Lint code  
uv run ruff check src tests

# Type checking
uv run mypy src
```