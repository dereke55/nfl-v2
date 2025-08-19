#!/usr/bin/env python
"""List all registered routes in the FastAPI app."""

from nfl_analyzer.api.main import app
from fastapi.routing import APIRoute

print("All registered routes:")
print("=" * 60)

for route in app.routes:
    if isinstance(route, APIRoute):
        methods = ", ".join(route.methods)
        print(f"{methods:8} {route.path:40} -> {route.name}")

print("\n" + "=" * 60)
print("\nRoutes containing 'fetch':")
for route in app.routes:
    if isinstance(route, APIRoute) and 'fetch' in route.path.lower():
        print(f"{', '.join(route.methods):8} {route.path}")
        if hasattr(route, 'dependencies'):
            print(f"  Dependencies: {route.dependencies}")
        if hasattr(route, 'response_model'):
            print(f"  Response model: {route.response_model}")