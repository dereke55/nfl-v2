# NFL Analyzer Admin Guide

## Overview
The NFL Analyzer now includes comprehensive admin functionality for database management and system monitoring.

## Completed Features

### 1. API Endpoints
All UI API endpoints have been implemented with real data from the database:

#### Stats Endpoints (`/api/v1/stats/`)
- `GET /overview` - Dashboard statistics (teams, players, games counts)
- `GET /activity` - Activity data for charts
- `GET /health` - System health checks
- `GET /recent-activity` - Recent database operations
- `GET /summary/{entity_type}` - Entity summaries (teams/players/games)

#### Admin Endpoints (`/api/v1/admin/`)
- `POST /purge-database` - Delete all data (keeps schema)
- `POST /reset-database` - Drop and recreate all tables
- `GET /database-stats` - Get table record counts and DB size
- `POST /seed-sample-data` - Populate with test data
- `GET /system-info` - System configuration details

#### Fetcher Endpoints (`/api/v1/fetch/`)
- `POST /preview` - Preview URL content
- `POST /fetch` - Fetch URL data
- `GET /status` - Fetcher service status

### 2. UI Features

#### Admin Panel (`/admin`)
- **Authentication**: Token-based access (default: `nfl-admin-2024`)
- **Database Statistics**: Real-time table counts and database size
- **Danger Zone**: 
  - Purge Database - Removes all data while keeping schema
  - Reset Database - Complete database reset
- **Data Management**:
  - Seed Sample Data - Populate with test data
- **System Information**: Configuration and feature status

#### Dashboard Updates
- Removed all mock data
- Connected to real API endpoints
- Live activity charts from database
- Real-time health monitoring
- Actual recent activity feed

### 3. Database Management
- Database properly initialized at `nfl_framework/data/nfl.db`
- Init script available: `uv run python init_db.py`
- Schema includes: Teams, Players, Games, Statistics, Stadiums
- Full audit trail support in models

## How to Use

### Starting the System

1. **Start the API Server**:
   ```bash
   cd nfl_framework
   uv run python -m nfl_analyzer.api.main
   ```
   The API will be available at http://localhost:8000

2. **Start the Web UI**:
   ```bash
   cd web-ui
   npm run dev
   ```
   The UI will be available at http://localhost:5173

### Using the Admin Panel

1. Navigate to the Admin section in the sidebar (shield icon at bottom)
2. Enter the admin token: `nfl-admin-2024`
3. You can now:
   - View database statistics
   - Purge all data
   - Reset the database completely
   - Seed sample data for testing

### Database Operations

#### Purge Data
- Deletes all records from all tables
- Keeps the database schema intact
- Useful for clearing test data

#### Reset Database
- Drops all tables
- Recreates the schema from scratch
- Complete fresh start

#### Seed Sample Data
- Adds 8 sample teams
- Creates players for each team
- Generates sample games
- Includes team statistics

### API Testing

You can test the API endpoints directly:

```bash
# Get dashboard stats
curl http://localhost:8000/api/v1/stats/overview

# Get system health
curl http://localhost:8000/api/v1/stats/health

# Admin operations (requires token)
curl -X POST http://localhost:8000/api/v1/admin/database-stats \
  -H "X-Admin-Token: nfl-admin-2024"

# Seed sample data
curl -X POST http://localhost:8000/api/v1/admin/seed-sample-data \
  -H "X-Admin-Token: nfl-admin-2024"
```

## Security Notes

- The admin token is currently hardcoded for development
- In production, implement proper authentication
- Admin endpoints require the X-Admin-Token header
- All destructive operations require confirmation

## Data Flow

1. **No Mock Data**: All UI components now fetch real data from the database
2. **Real-time Updates**: Dashboard refreshes every 30 seconds
3. **Database-driven**: All statistics come from actual database queries
4. **Audit Trail**: All models include created_at/updated_at timestamps

## Next Steps

For production deployment:
1. Implement proper authentication system
2. Add role-based access control
3. Set up database backups
4. Configure production database (PostgreSQL)
5. Add rate limiting for API endpoints
6. Implement caching layer