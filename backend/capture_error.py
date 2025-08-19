#!/usr/bin/env python
"""Capture the exact error response."""

import uvicorn
from fastapi import Request, Response
from fastapi.responses import JSONResponse
from nfl_analyzer.api.main import app
import json

# Store original exception handler
original_handler = app.exception_handlers.get(403)

@app.exception_handler(403)
async def custom_403_handler(request: Request, exc):
    print(f"\n{'='*60}")
    print(f"403 ERROR INTERCEPTED!")
    print(f"Request URL: {request.url}")
    print(f"Request method: {request.method}")
    print(f"Exception type: {type(exc)}")
    print(f"Exception: {exc}")
    if hasattr(exc, 'detail'):
        print(f"Detail: {exc.detail}")
    if hasattr(exc, 'body'):
        print(f"Body: {exc.body}")
    print(f"{'='*60}\n")
    
    # Return the original error
    return JSONResponse(
        status_code=403,
        content={"detail": str(exc.detail) if hasattr(exc, 'detail') else str(exc)}
    )

# Also add a catch-all exception handler
@app.exception_handler(Exception)
async def catch_all(request: Request, exc):
    print(f"\n{'='*60}")
    print(f"EXCEPTION CAUGHT!")
    print(f"Request URL: {request.url}")
    print(f"Request method: {request.method}")
    print(f"Exception type: {type(exc)}")
    print(f"Exception: {exc}")
    import traceback
    traceback.print_exc()
    print(f"{'='*60}\n")
    
    # Re-raise to let FastAPI handle it
    raise exc

if __name__ == "__main__":
    print("Starting server with error capture...")
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")