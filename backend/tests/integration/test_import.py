#!/usr/bin/env python
"""Test which fetcher module is being imported."""

import sys
sys.path.insert(0, '/home/derek/dev/personal/nfl-v2/nfl_framework/src')

from nfl_analyzer.api.endpoints import fetcher

print(f"Fetcher module location: {fetcher.__file__}")
print(f"Router path: {fetcher.router}")

# Check if fetch-and-extract endpoint exists
for route in fetcher.router.routes:
    if hasattr(route, 'path'):
        print(f"Route: {route.path}")