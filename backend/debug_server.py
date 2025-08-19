#!/usr/bin/env python
"""Debug server to test the API."""

import uvicorn
from nfl_analyzer.api.main import app

# Add debug middleware
from fastapi import Request
import time

@app.middleware("http")
async def debug_middleware(request: Request, call_next):
    start = time.time()
    print(f"\n{'='*50}")
    print(f"Incoming request: {request.method} {request.url.path}")
    print(f"Headers: {dict(request.headers)}")
    
    # Check if body exists
    if request.method in ["POST", "PUT", "PATCH"]:
        body = await request.body()
        print(f"Body: {body[:200] if body else 'No body'}")
        # Need to recreate request with body since we consumed it
        from starlette.datastructures import Headers
        from starlette.requests import Request as StarletteRequest
        
        request = StarletteRequest(
            request.scope,
            receive=lambda: {"type": "http.request", "body": body}
        )
    
    response = await call_next(request)
    
    print(f"Response status: {response.status_code}")
    print(f"Time: {time.time() - start:.3f}s")
    print(f"{'='*50}\n")
    
    return response

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")