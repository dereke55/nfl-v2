#!/usr/bin/env python
"""Test the endpoint directly without going through the full server."""

import asyncio
from fastapi.testclient import TestClient
from nfl_analyzer.api.main import app

client = TestClient(app)

# Test the endpoint
response = client.post(
    "/api/v1/fetch/fetch-and-extract",
    json={
        "url": "https://example.com",
        "force_refresh": False
    },
    headers={
        "Content-Type": "application/json"
    }
)

print(f"Status Code: {response.status_code}")
print(f"Headers: {dict(response.headers)}")

if response.status_code != 200:
    print(f"Error Response: {response.text}")
else:
    print(f"Success! Response keys: {response.json().keys()}")