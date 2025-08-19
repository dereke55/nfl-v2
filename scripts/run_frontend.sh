#!/bin/bash

# NFL Frontend Runner Script
# This script starts the NFL frontend development server with proper configuration

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
FRONTEND_DIR="$(dirname "$0")/../frontend"
HOST="${VITE_HOST:-localhost}"
PORT="${VITE_PORT:-5173}"
API_URL="${VITE_API_URL:-http://localhost:8000}"

# Function to print colored output
print_color() {
    color=$1
    message=$2
    echo -e "${color}${message}${NC}"
}

# Check if we're in the right directory
if [ ! -d "$FRONTEND_DIR" ]; then
    print_color $RED "Error: Frontend directory not found at $FRONTEND_DIR"
    exit 1
fi

cd "$FRONTEND_DIR"

# Set ENV_FILE after changing directory
ENV_FILE=".env"

# Check if node is installed
if ! command -v node &> /dev/null; then
    print_color $RED "Error: Node.js is not installed"
    print_color $YELLOW "Install Node.js: https://nodejs.org/"
    exit 1
fi

# Check if npm is installed
if ! command -v npm &> /dev/null; then
    print_color $RED "Error: npm is not installed"
    print_color $YELLOW "npm usually comes with Node.js installation"
    exit 1
fi

# Display Node and npm versions
NODE_VERSION=$(node --version)
NPM_VERSION=$(npm --version)
print_color $BLUE "Node.js version: $NODE_VERSION"
print_color $BLUE "npm version: $NPM_VERSION"

# Check if .env file exists
if [ ! -f "$ENV_FILE" ]; then
    print_color $YELLOW "Warning: .env file not found, creating with default settings..."
    cat > "$ENV_FILE" << EOF
# Frontend Environment Variables
VITE_API_URL=$API_URL
VITE_APP_TITLE=NFL Analysis Platform
VITE_APP_VERSION=2.0.0
EOF
    print_color $GREEN "Created .env file with default settings"
else
    print_color $GREEN "Using existing .env file"
fi

# Check if node_modules exists, install dependencies if not
if [ ! -d "node_modules" ]; then
    print_color $YELLOW "Installing dependencies..."
    npm install
    print_color $GREEN "Dependencies installed successfully"
else
    # Check if package.json is newer than node_modules
    if [ "package.json" -nt "node_modules" ]; then
        print_color $YELLOW "package.json has been updated, reinstalling dependencies..."
        npm install
        print_color $GREEN "Dependencies updated successfully"
    fi
fi

# Check if the backend is running
print_color $BLUE "Checking backend connection..."
if curl -s -o /dev/null -w "%{http_code}" "$API_URL/api/health" | grep -q "200"; then
    print_color $GREEN "✓ Backend is running at $API_URL"
else
    print_color $YELLOW "⚠ Warning: Backend is not responding at $API_URL"
    print_color $YELLOW "Make sure to run the backend server: ./scripts/run_backend.sh"
fi

# Build or dev mode based on argument
if [ "$1" = "build" ]; then
    print_color $GREEN "Building frontend for production..."
    npm run build
    print_color $GREEN "Build complete! Files are in the 'dist' directory"
    
    # Optional: serve the built files
    if [ "$2" = "serve" ]; then
        print_color $GREEN "Serving production build..."
        npx serve -s dist -l "$PORT"
    fi
elif [ "$1" = "preview" ]; then
    print_color $GREEN "Building and previewing production build..."
    npm run build
    npm run preview -- --host "$HOST" --port "$PORT"
else
    # Start the development server
    print_color $GREEN "Starting NFL Frontend Development Server..."
    print_color $GREEN "Host: http://$HOST:$PORT"
    print_color $GREEN "API URL: $API_URL"
    print_color $YELLOW "Running in development mode with hot-reload..."
    
    # Check if running in WSL and open browser
    if grep -qi microsoft /proc/version 2>/dev/null; then
        print_color $BLUE "Detected WSL environment"
        # Optionally open browser in Windows
        if command -v wslview &> /dev/null; then
            (sleep 2 && wslview "http://$HOST:$PORT") &
        fi
    fi
    
    # Start the Vite development server
    exec npm run dev -- --host "$HOST" --port "$PORT"
fi