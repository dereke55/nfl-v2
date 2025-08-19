#!/bin/bash
# Convenience wrapper for the main run_all.sh script
exec "$(dirname "$0")/scripts/run_all.sh" "$@"