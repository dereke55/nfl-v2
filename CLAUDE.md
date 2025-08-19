# Claude Development Guide - NFL Analysis Platform v2

This document provides essential information for Claude or other AI assistants working on the NFL Analysis Platform project.

## Project Overview

The NFL Analysis Platform is a comprehensive system for analyzing NFL data from multiple sources. It combines a Python/FastAPI backend with a React/TypeScript frontend to provide data aggregation, normalization, analysis, and visualization capabilities.

## Project Structure

```
nfl-v2/
├── backend/                    # Python backend application
│   ├── src/
│   │   ├── nfl_analyzer/      # Main backend package
│   │   │   ├── api/           # REST API layer
│   │   │   ├── core/          # Core functionality
│   │   │   ├── models/        # SQLAlchemy models
│   │   │   ├── sources/       # Data source adapters
│   │   │   ├── mappers/       # Data transformation
│   │   │   ├── analyzers/     # Analysis modules
│   │   │   ├── audit/         # Audit system
│   │   │   └── utils/         # Utilities
│   │   └── nfl_framework/     # Legacy compatibility
│   ├── tests/                 # Python test suite
│   │   ├── unit/             # Unit tests
│   │   ├── integration/      # Integration tests
│   │   ├── fixtures/         # Test fixtures
│   │   └── conftest.py       # Pytest configuration
│   ├── migrations/            # Database migrations
│   ├── data/                  # Database files
│   ├── cache/                 # Cache directory
│   ├── logs/                  # Log files
│   └── pyproject.toml         # Backend dependencies (uv)
├── frontend/                   # React frontend application
│   ├── src/
│   │   ├── api/              # API client
│   │   ├── components/       # React components
│   │   ├── pages/            # Page components
│   │   ├── stores/           # State management
│   │   ├── hooks/            # Custom hooks
│   │   └── utils/            # Utilities
│   ├── public/               # Static assets
│   ├── tests/                # Frontend tests
│   ├── package.json          # Frontend dependencies
│   └── vite.config.ts        # Vite configuration
├── docs/                      # Documentation
│   ├── ADMIN_GUIDE.md        # Admin documentation
│   ├── README_COMPREHENSIVE.md # Detailed docs
│   └── examples/             # HTML test files
├── scripts/                   # Utility scripts
│   └── run_backend.sh        # Backend startup script
├── CLAUDE.md                  # This file (AI guide)
├── README.md                  # Main project README
└── pyproject.toml            # Workspace configuration
```

## Technology Stack

### Backend
- **Python 3.12+**: Latest Python for modern features
- **uv**: Fast, modern package manager (NOT pip/poetry)
- **FastAPI**: High-performance async web framework
- **SQLAlchemy 2.0**: Modern ORM with async support
- **SQLite**: Default database (PostgreSQL ready)
- **Pydantic**: Data validation and settings
- **httpx/aiohttp**: Async HTTP clients
- **BeautifulSoup4**: HTML parsing for scraping

### Frontend
- **React 18**: UI framework
- **TypeScript**: Type-safe JavaScript
- **Vite**: Fast build tool
- **TanStack Query**: Data fetching
- **TanStack Table**: Data tables
- **Tailwind CSS**: Utility-first CSS
- **Zustand**: State management

## Development Setup

### Backend Setup

```bash
cd backend

# Install dependencies using uv
uv sync --all-extras

# Create .env file
cat > .env << EOF
DATABASE_URL=sqlite+aiosqlite:///./data/nfl.db
DATABASE_ECHO=false
API_HOST=0.0.0.0
API_PORT=8000
LOG_LEVEL=INFO
LOG_FILE=logs/nfl_framework.log
DEFAULT_SEASON=2024
ENVIRONMENT=development
DEBUG=false
EOF

# Initialize database
uv run python -c "from nfl_analyzer.core.database import DatabaseManager; import asyncio; db = DatabaseManager(); asyncio.run(db.create_tables())"

# Run the backend
uv run uvicorn nfl_analyzer.api.main:app --reload --host 0.0.0.0 --port 8000
```

### Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Create .env file
cat > .env << EOF
VITE_API_URL=http://localhost:8000
EOF

# Run development server
npm run dev
```

### Running Tests

```bash
# Backend tests
cd backend
uv run pytest tests/unit -v
uv run pytest tests/integration -v
uv run pytest --cov=nfl_analyzer --cov-report=html

# Frontend tests
cd frontend
npm test
npm run test:coverage
```

### Code Quality

```bash
# Backend
cd backend
uv run black src tests          # Format code
uv run ruff check src tests     # Lint code
uv run mypy src                 # Type checking

# Frontend
cd frontend
npm run lint                    # ESLint
npm run type-check              # TypeScript
npm run format                  # Prettier
```

## Key Components

### Backend Components

#### 1. Models (`backend/src/nfl_analyzer/models/`)
- **Team**: NFL teams with conference/division
- **Player**: Players with positions and stats
- **Game**: Games with scores and metadata
- **Stadium**: Stadium information
- **Statistics**: Team, player, and game statistics

#### 2. Data Sources (`backend/src/nfl_analyzer/sources/`)
- **NFLComSource**: Official NFL data
- **ESPNSource**: ESPN API integration
- **ProFootballReferenceSource**: Web scraping PFR

#### 3. API Endpoints (`backend/src/nfl_analyzer/api/endpoints/`)
- `/api/v1/teams`: Team operations
- `/api/v1/players`: Player operations
- `/api/v1/games`: Game data
- `/api/v1/stats`: Statistics
- `/api/v1/analysis`: Advanced analysis
- `/api/v1/fetcher`: Data fetching
- `/api/v1/admin`: Admin operations

### Frontend Components

#### 1. Pages (`frontend/src/pages/`)
- **Dashboard**: Main overview
- **Teams**: Team management
- **Players**: Player data
- **Games**: Game information
- **Analytics**: Data analysis
- **Fetcher**: Data source management
- **Admin**: Administration

#### 2. Components (`frontend/src/components/`)
- **common/**: Reusable UI components
- **features/**: Feature-specific components
- **layout/**: Layout components

## Common Development Tasks

### Adding a New Data Source

1. Create source class in `backend/src/nfl_analyzer/sources/`
2. Inherit from `DataSource` base class
3. Implement required methods (fetch_teams, fetch_players, etc.)
4. Register with `SourceRegistry`
5. Create corresponding mappers
6. Add tests

### Adding a New API Endpoint

1. Create/update router in `backend/src/nfl_analyzer/api/endpoints/`
2. Define Pydantic schemas for request/response
3. Implement endpoint logic
4. Include router in `main.py`
5. Add tests
6. Update frontend API client

### Adding a New Frontend Page

1. Create page component in `frontend/src/pages/`
2. Add route in main router
3. Create API integration in `frontend/src/api/`
4. Add navigation item if needed
5. Create tests

### Database Migrations

```bash
cd backend

# Create a new migration
uv run alembic revision -m "description"

# Run migrations
uv run alembic upgrade head

# Rollback one migration
uv run alembic downgrade -1
```

## Testing Guidelines

### Backend Testing

- **Unit Tests**: Test individual functions/classes
- **Integration Tests**: Test API endpoints
- **Use fixtures**: Share test data via `conftest.py`
- **Mock external calls**: Don't hit real APIs in tests
- **Test edge cases**: Include error conditions

### Frontend Testing

- **Component Tests**: Test React components
- **Integration Tests**: Test page flows
- **Mock API calls**: Use MSW or similar
- **Test accessibility**: Include a11y tests

## Performance Considerations

1. **Database**:
   - Use eager loading for relationships
   - Implement query pagination
   - Add indexes for common queries
   - Consider caching frequent queries

2. **API**:
   - Implement response caching
   - Use async/await throughout
   - Add rate limiting
   - Batch operations when possible

3. **Frontend**:
   - Lazy load components
   - Implement virtual scrolling for large lists
   - Use React Query for caching
   - Optimize bundle size

## Security Considerations

1. **API Security**:
   - Input validation with Pydantic
   - SQL injection prevention (SQLAlchemy)
   - Rate limiting
   - CORS configuration

2. **Authentication** (TODO):
   - JWT tokens
   - Role-based access control
   - Secure password storage

3. **Data Protection**:
   - Environment variables for secrets
   - HTTPS in production
   - Audit logging

## Deployment

### Production Configuration

```bash
# Backend production settings
DATABASE_URL=postgresql://...
ENVIRONMENT=production
DEBUG=false
API_WORKERS=4

# Frontend production build
npm run build
```

### Docker Deployment

```dockerfile
# Backend Dockerfile (TODO)
FROM python:3.12-slim
# ...

# Frontend Dockerfile (TODO)
FROM node:20-alpine
# ...
```

## Common Issues & Solutions

### Issue: Database connection errors
**Solution**: Check DATABASE_URL, ensure database exists, run migrations

### Issue: CORS errors in frontend
**Solution**: Check API_CORS_ORIGINS in backend settings

### Issue: Import errors in Python
**Solution**: Ensure uv sync completed, check PYTHONPATH

### Issue: TypeScript errors in frontend
**Solution**: Run npm install, check tsconfig.json

## Project Conventions

### Code Style
- **Python**: Black formatting, Ruff linting, type hints
- **TypeScript**: Prettier formatting, ESLint rules
- **Commits**: Conventional commits (feat:, fix:, docs:, etc.)

### Naming Conventions
- **Python**: snake_case for functions/variables, PascalCase for classes
- **TypeScript**: camelCase for functions/variables, PascalCase for components
- **Database**: snake_case for tables/columns
- **API**: kebab-case for URLs, camelCase for JSON

### File Organization
- One component per file
- Group related functionality
- Keep files under 500 lines
- Extract reusable logic

## Important Notes

1. **Package Manager**: Always use `uv` for Python, never pip or poetry
2. **Async First**: Use async/await throughout the backend
3. **Type Safety**: Use type hints in Python, TypeScript in frontend
4. **Testing**: Write tests for new features
5. **Documentation**: Update docs when adding features

## TODO/Roadmap

### High Priority
- [ ] Complete authentication system
- [ ] Implement real-time updates (WebSocket)
- [ ] Add comprehensive error handling
- [ ] Complete analyzer modules

### Medium Priority
- [ ] Add data export functionality
- [ ] Implement batch operations
- [ ] Create admin dashboard
- [ ] Add performance monitoring

### Low Priority
- [ ] GraphQL API
- [ ] Machine learning predictions
- [ ] Mobile app
- [ ] Advanced visualizations

## Development Commands Quick Reference

```bash
# Backend
cd backend
uv sync --all-extras            # Install deps
uv run pytest                   # Run tests
uv run black src tests          # Format
uv run ruff check src tests     # Lint
uv run mypy src                 # Type check
uv run uvicorn nfl_analyzer.api.main:app --reload  # Run server

# Frontend
cd frontend
npm install                     # Install deps
npm run dev                     # Dev server
npm test                        # Run tests
npm run build                   # Production build
npm run lint                    # Lint
npm run type-check             # Type check
```

## Contact

For questions or issues, check the README.md or create an issue in the repository.