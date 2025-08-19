#!/usr/bin/env python
"""Test CORS preflight request."""

import httpx

# Test OPTIONS request (CORS preflight)
print("Testing CORS preflight (OPTIONS):")
response = httpx.options(
    "http://localhost:8000/api/v1/fetch/fetch-and-extract",
    headers={
        "Origin": "http://localhost:3001",
        "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "content-type"
    }
)
print(f"Status: {response.status_code}")
print(f"Headers: {dict(response.headers)}")
print()

# Test actual POST request with CORS headers
print("Testing POST with CORS headers:")
response = httpx.post(
    "http://localhost:8000/api/v1/fetch/fetch-and-extract",
    json={
        "url": "https://example.com",
        "force_refresh": False
    },
    headers={
        "Origin": "http://localhost:3001",
        "Content-Type": "application/json"
    }
)
print(f"Status: {response.status_code}")
if response.status_code != 200:
    print(f"Error: {response.text}")