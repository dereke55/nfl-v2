#!/bin/bash

# NFL Platform Full Stack Runner
# This script starts both the backend API and frontend development servers

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
MAGENTA='\033[0;35m'
NC='\033[0m' # No Color

# Configuration
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
BACKEND_DIR="$PROJECT_ROOT/backend"
FRONTEND_DIR="$PROJECT_ROOT/frontend"

# Backend settings
BACKEND_HOST="${API_HOST:-0.0.0.0}"
BACKEND_PORT="${API_PORT:-8001}"
LOG_LEVEL="${LOG_LEVEL:-info}"

# Frontend settings
FRONTEND_HOST="${VITE_HOST:-localhost}"
FRONTEND_PORT="${VITE_PORT:-5173}"
API_URL="${VITE_API_URL:-http://localhost:$BACKEND_PORT}"

# Process tracking
BACKEND_PID=""
FRONTEND_PID=""
LOG_FILE="$PROJECT_ROOT/logs/startup.log"

# Function to print colored output
print_color() {
    color=$1
    message=$2
    echo -e "${color}${message}${NC}"
}

# Function to print section headers
print_header() {
    echo ""
    print_color $CYAN "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    print_color $CYAN "  $1"
    print_color $CYAN "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
}

# Function to check dependencies
check_dependencies() {
    local missing_deps=0
    
    # Check Python and uv
    if ! command -v python3 &> /dev/null; then
        print_color $RED "✗ Python 3 is not installed"
        missing_deps=1
    else
        PYTHON_VERSION=$(python3 --version 2>&1 | cut -d' ' -f2)
        print_color $GREEN "✓ Python $PYTHON_VERSION found"
    fi
    
    if ! command -v uv &> /dev/null; then
        print_color $RED "✗ uv is not installed"
        print_color $YELLOW "  Install with: curl -LsSf https://astral.sh/uv/install.sh | sh"
        missing_deps=1
    else
        UV_VERSION=$(uv --version 2>&1 | cut -d' ' -f2)
        print_color $GREEN "✓ uv $UV_VERSION found"
    fi
    
    # Check Node and npm
    if ! command -v node &> /dev/null; then
        print_color $RED "✗ Node.js is not installed"
        print_color $YELLOW "  Install from: https://nodejs.org/"
        missing_deps=1
    else
        NODE_VERSION=$(node --version)
        print_color $GREEN "✓ Node.js $NODE_VERSION found"
    fi
    
    if ! command -v npm &> /dev/null; then
        print_color $RED "✗ npm is not installed"
        missing_deps=1
    else
        NPM_VERSION=$(npm --version)
        print_color $GREEN "✓ npm $NPM_VERSION found"
    fi
    
    return $missing_deps
}

# Function to setup backend
setup_backend() {
    print_header "Setting up Backend"
    
    cd "$BACKEND_DIR"
    
    # Check for .env file
    if [ ! -f ".env" ]; then
        print_color $YELLOW "Creating backend .env file..."
        cat > .env << EOF
DATABASE_URL=sqlite+aiosqlite:///./data/nfl.db
DATABASE_ECHO=false
API_HOST=$BACKEND_HOST
API_PORT=$BACKEND_PORT
LOG_LEVEL=$LOG_LEVEL
LOG_FILE=logs/nfl_framework.log
DEFAULT_SEASON=2024
ENVIRONMENT=development
DEBUG=false
EOF
        print_color $GREEN "✓ Backend .env created"
    else
        print_color $GREEN "✓ Backend .env exists"
    fi
    
    # Install dependencies if needed
    if [ ! -d ".venv" ]; then
        print_color $YELLOW "Installing backend dependencies..."
        uv sync --all-extras > /dev/null 2>&1
        print_color $GREEN "✓ Backend dependencies installed"
    else
        print_color $GREEN "✓ Backend dependencies found"
    fi
    
    # Initialize database if needed
    if [ ! -f "data/nfl.db" ]; then
        print_color $YELLOW "Initializing database..."
        mkdir -p data
        uv run python -c "from nfl_analyzer.core.database import DatabaseManager; import asyncio; db = DatabaseManager(); asyncio.run(db.create_tables())" > /dev/null 2>&1
        print_color $GREEN "✓ Database initialized"
    else
        print_color $GREEN "✓ Database exists"
    fi
}

# Function to setup frontend
setup_frontend() {
    print_header "Setting up Frontend"
    
    cd "$FRONTEND_DIR"
    
    # Check for .env file
    if [ ! -f ".env" ]; then
        print_color $YELLOW "Creating frontend .env file..."
        cat > .env << EOF
# Frontend Environment Variables
VITE_API_URL=$API_URL
VITE_APP_TITLE=NFL Analysis Platform
VITE_APP_VERSION=2.0.0
EOF
        print_color $GREEN "✓ Frontend .env created"
    else
        print_color $GREEN "✓ Frontend .env exists"
    fi
    
    # Install dependencies if needed
    if [ ! -d "node_modules" ]; then
        print_color $YELLOW "Installing frontend dependencies..."
        npm install > /dev/null 2>&1
        print_color $GREEN "✓ Frontend dependencies installed"
    else
        # Check if package.json is newer than node_modules
        if [ "package.json" -nt "node_modules" ]; then
            print_color $YELLOW "Updating frontend dependencies..."
            npm install > /dev/null 2>&1
            print_color $GREEN "✓ Frontend dependencies updated"
        else
            print_color $GREEN "✓ Frontend dependencies found"
        fi
    fi
}

# Function to start backend
start_backend() {
    print_header "Starting Backend Server"
    
    cd "$BACKEND_DIR"
    
    # Start backend in background
    print_color $BLUE "Starting backend on http://$BACKEND_HOST:$BACKEND_PORT"
    
    uv run uvicorn nfl_analyzer.api.main:app \
        --reload \
        --host "$BACKEND_HOST" \
        --port "$BACKEND_PORT" \
        --log-level "$LOG_LEVEL" \
        > "$PROJECT_ROOT/logs/backend.log" 2>&1 &
    
    BACKEND_PID=$!
    
    # Wait for backend to be ready
    print_color $YELLOW "Waiting for backend to start..."
    for i in {1..30}; do
        if curl -s -o /dev/null "http://localhost:$BACKEND_PORT/"; then
            print_color $GREEN "✓ Backend is running (PID: $BACKEND_PID)"
            return 0
        fi
        sleep 1
    done
    
    print_color $RED "✗ Backend failed to start"
    return 1
}

# Function to start frontend
start_frontend() {
    print_header "Starting Frontend Server"
    
    cd "$FRONTEND_DIR"
    
    # Start frontend in background
    print_color $BLUE "Starting frontend on http://$FRONTEND_HOST:$FRONTEND_PORT"
    
    npm run dev -- --host "$FRONTEND_HOST" --port "$FRONTEND_PORT" \
        > "$PROJECT_ROOT/logs/frontend.log" 2>&1 &
    
    FRONTEND_PID=$!
    
    # Wait for frontend to be ready
    print_color $YELLOW "Waiting for frontend to start..."
    for i in {1..30}; do
        if curl -s -o /dev/null "http://localhost:$FRONTEND_PORT/"; then
            print_color $GREEN "✓ Frontend is running (PID: $FRONTEND_PID)"
            return 0
        fi
        sleep 1
    done
    
    print_color $RED "✗ Frontend failed to start"
    return 1
}

# Function to show status
show_status() {
    print_header "Services Status"
    
    print_color $GREEN "✓ Backend:  http://localhost:$BACKEND_PORT"
    print_color $GREEN "✓ API Docs: http://localhost:$BACKEND_PORT/api/docs"
    print_color $GREEN "✓ Frontend: http://localhost:$FRONTEND_PORT"
    
    echo ""
    print_color $YELLOW "Logs:"
    print_color $YELLOW "  Backend:  $PROJECT_ROOT/logs/backend.log"
    print_color $YELLOW "  Frontend: $PROJECT_ROOT/logs/frontend.log"
    
    echo ""
    print_color $CYAN "Press Ctrl+C to stop all services"
}

# Function to cleanup on exit
cleanup() {
    echo ""
    print_header "Shutting down services"
    
    if [ ! -z "$FRONTEND_PID" ]; then
        print_color $YELLOW "Stopping frontend (PID: $FRONTEND_PID)..."
        kill $FRONTEND_PID 2>/dev/null || true
        # Also kill the npm/node process
        pkill -P $FRONTEND_PID 2>/dev/null || true
    fi
    
    if [ ! -z "$BACKEND_PID" ]; then
        print_color $YELLOW "Stopping backend (PID: $BACKEND_PID)..."
        kill $BACKEND_PID 2>/dev/null || true
        # Also kill the uvicorn process
        pkill -P $BACKEND_PID 2>/dev/null || true
    fi
    
    # Kill any remaining processes
    pkill -f "uvicorn nfl_analyzer.api.main:app" 2>/dev/null || true
    pkill -f "vite.*--port $FRONTEND_PORT" 2>/dev/null || true
    
    print_color $GREEN "✓ All services stopped"
    exit 0
}

# Function to monitor logs
monitor_logs() {
    # Optional: tail logs in the background
    if [ "$1" = "--logs" ] || [ "$1" = "-l" ]; then
        print_header "Following Logs"
        tail -f "$PROJECT_ROOT/logs/backend.log" "$PROJECT_ROOT/logs/frontend.log" &
        TAIL_PID=$!
    fi
}

# Function to handle different modes
handle_mode() {
    case "$1" in
        "backend"|"--backend"|"-b")
            setup_backend
            start_backend
            print_header "Backend Only Mode"
            print_color $GREEN "✓ Backend:  http://localhost:$BACKEND_PORT"
            print_color $GREEN "✓ API Docs: http://localhost:$BACKEND_PORT/api/docs"
            ;;
        "frontend"|"--frontend"|"-f")
            setup_frontend
            start_frontend
            print_header "Frontend Only Mode"
            print_color $GREEN "✓ Frontend: http://localhost:$FRONTEND_PORT"
            ;;
        "status"|"--status"|"-s")
            print_header "Checking Service Status"
            if curl -s -o /dev/null "http://localhost:$BACKEND_PORT/"; then
                print_color $GREEN "✓ Backend is running"
            else
                print_color $RED "✗ Backend is not running"
            fi
            if curl -s -o /dev/null "http://localhost:$FRONTEND_PORT/"; then
                print_color $GREEN "✓ Frontend is running"
            else
                print_color $RED "✗ Frontend is not running"
            fi
            exit 0
            ;;
        "stop"|"--stop")
            print_header "Stopping All Services"
            pkill -f "uvicorn nfl_analyzer.api.main:app" 2>/dev/null || true
            pkill -f "vite" 2>/dev/null || true
            print_color $GREEN "✓ All services stopped"
            exit 0
            ;;
        "help"|"--help"|"-h")
            print_header "NFL Platform Runner - Help"
            echo ""
            echo "Usage: $0 [OPTION]"
            echo ""
            echo "Options:"
            echo "  (no option)     Start both backend and frontend"
            echo "  --backend, -b   Start backend only"
            echo "  --frontend, -f  Start frontend only"
            echo "  --status, -s    Check service status"
            echo "  --stop          Stop all services"
            echo "  --logs, -l      Follow logs (with any mode)"
            echo "  --help, -h      Show this help message"
            echo ""
            echo "Environment Variables:"
            echo "  API_HOST        Backend host (default: 0.0.0.0)"
            echo "  API_PORT        Backend port (default: 8001)"
            echo "  VITE_HOST       Frontend host (default: localhost)"
            echo "  VITE_PORT       Frontend port (default: 5173)"
            echo "  LOG_LEVEL       Log level (default: INFO)"
            echo ""
            echo "Examples:"
            echo "  $0                    # Start both services"
            echo "  $0 --backend          # Start backend only"
            echo "  $0 --frontend         # Start frontend only"
            echo "  $0 --logs             # Start both and follow logs"
            echo "  API_PORT=8080 $0      # Start with custom backend port"
            exit 0
            ;;
        "")
            # Default: start both
            setup_backend
            setup_frontend
            start_backend
            start_frontend
            show_status
            ;;
        *)
            print_color $RED "Unknown option: $1"
            echo "Use --help for usage information"
            exit 1
            ;;
    esac
}

# Main execution
main() {
    # Setup trap for cleanup
    trap cleanup SIGINT SIGTERM EXIT
    
    # Create logs directory
    mkdir -p "$PROJECT_ROOT/logs"
    
    # Clear screen for better visibility
    clear
    
    print_header "NFL Analysis Platform v2.0"
    print_color $MAGENTA "Full Stack Development Environment"
    
    # Check dependencies
    print_header "Checking Dependencies"
    if ! check_dependencies; then
        print_color $RED "✗ Missing required dependencies"
        exit 1
    fi
    
    # Handle mode
    handle_mode "$1"
    
    # Monitor logs if requested
    monitor_logs "$2"
    
    # Keep script running
    if [ ! -z "$BACKEND_PID" ] || [ ! -z "$FRONTEND_PID" ]; then
        wait
    fi
}

# Run main function
main "$@"