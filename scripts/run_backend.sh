#!/bin/bash

# NFL Backend Runner Script
# This script starts the NFL backend server with proper configuration

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Configuration
BACKEND_DIR="$(dirname "$0")/../backend"
ENV_FILE=".env"

# Function to print colored output
print_color() {
    color=$1
    message=$2
    echo -e "${color}${message}${NC}"
}

# Check if we're in the right directory
if [ ! -d "$BACKEND_DIR" ]; then
    print_color $RED "Error: Backend directory not found at $BACKEND_DIR"
    exit 1
fi

cd "$BACKEND_DIR"

# Check if uv is installed
if ! command -v uv &> /dev/null; then
    print_color $RED "Error: uv is not installed"
    print_color $YELLOW "Install uv: curl -LsSf https://astral.sh/uv/install.sh | sh"
    exit 1
fi

# Check if .env file exists - this is required
if [ ! -f "$ENV_FILE" ]; then
    print_color $RED "Error: .env file not found at $ENV_FILE"
    print_color $YELLOW "Please create a .env file with the following configuration:"
    cat << EOF

DATABASE__URL=sqlite+aiosqlite:///./data/nfl.db
DATABASE__ECHO=false
API__HOST=0.0.0.0
API__PORT=8001
API__CORS_ORIGINS='["http://localhost:3000", "http://localhost:3001", "http://localhost:5173", "http://localhost:5174"]'
LOGGING__LEVEL=INFO
LOGGING__FILE=logs/nfl_framework.log
ANALYSIS__DEFAULT_SEASON=2024
ENVIRONMENT=development
DEBUG=false
EOF
    print_color $YELLOW ""
    print_color $YELLOW "You can create this file by running:"
    print_color $GREEN "  cat > $BACKEND_DIR/.env << 'EOF'"
    print_color $GREEN "  <paste the above configuration>"
    print_color $GREEN "  EOF"
    exit 1
fi

# Source the .env file to get configuration values (required)
set -a
source "$ENV_FILE"
set +a

# Extract specific values we need
HOST="${API__HOST}"
PORT="${API__PORT}"
WORKERS="${API__WORKERS:-1}"
LOG_LEVEL="${LOGGING__LEVEL}"

# Validate required environment variables
if [ -z "$HOST" ] || [ -z "$PORT" ]; then
    print_color $RED "Error: Required environment variables are not set in .env file"
    print_color $YELLOW "Please ensure your .env file contains:"
    print_color $YELLOW "  API__HOST=<host address>"
    print_color $YELLOW "  API__PORT=<port number>"
    exit 1
fi

# Install dependencies if needed
if [ ! -d ".venv" ]; then
    print_color $YELLOW "Installing dependencies..."
    uv sync --all-extras
fi

# Function to check if port is in use
check_port() {
    local port=$1
    if lsof -Pi :$port -sTCP:LISTEN -t >/dev/null 2>&1; then
        return 0  # Port is in use
    else
        return 1  # Port is free
    fi
}

# Function to kill process on port
kill_port() {
    local port=$1
    local pids=$(lsof -ti:$port)
    if [ ! -z "$pids" ]; then
        print_color $YELLOW "Killing process(es) on port $port: $pids"
        kill -9 $pids 2>/dev/null || true
        sleep 1
    fi
}

# Check if port is already in use
if check_port $PORT; then
    print_color $YELLOW "Port $PORT is already in use"
    
    # Check for --kill flag
    if [ "$1" = "--kill" ] || [ "$2" = "--kill" ]; then
        kill_port $PORT
        print_color $GREEN "Cleared port $PORT"
    # Check for --auto flag
    elif [ "$1" = "--auto" ] || [ "$2" = "--auto" ]; then
        # Find an available port
        ORIGINAL_PORT=$PORT
        while check_port $PORT && [ $PORT -lt 9000 ]; do
            PORT=$((PORT + 1))
        done
        print_color $GREEN "Using alternative port: $PORT"
    else
        print_color $RED "Options:"
        print_color $YELLOW "  1. Run: $0 --kill     (kills existing process and starts new one)"
        print_color $YELLOW "  2. Run: $0 --auto     (finds and uses an available port)"
        print_color $YELLOW "  3. Manually kill process: kill $(lsof -ti:$PORT)"
        exit 1
    fi
fi

# Create necessary directories
mkdir -p data logs cache

# Initialize database if it doesn't exist
if [ ! -f "data/nfl.db" ]; then
    print_color $YELLOW "Initializing database..."
    uv run python -c "
from nfl_analyzer.core.database import DatabaseManager
import asyncio

async def init():
    db = DatabaseManager()
    await db.create_tables()
    await db.close()
    print('Database initialized successfully')

asyncio.run(init())
"
fi

# Start the server
print_color $GREEN "Starting NFL Backend Server..."
print_color $GREEN "Host: $HOST"
print_color $GREEN "Port: $PORT"
print_color $GREEN "Workers: $WORKERS"
print_color $GREEN "API Docs: http://$HOST:$PORT/api/docs"

if [ "$1" = "dev" ] || [ "$ENVIRONMENT" = "development" ]; then
    print_color $YELLOW "Running in development mode with auto-reload..."
    exec uv run uvicorn nfl_analyzer.api.main:app \
        --host "$HOST" \
        --port "$PORT" \
        --reload \
        --log-level info
else
    print_color $GREEN "Running in production mode..."
    exec uv run uvicorn nfl_analyzer.api.main:app \
        --host "$HOST" \
        --port "$PORT" \
        --workers "$WORKERS" \
        --log-level info
fi
