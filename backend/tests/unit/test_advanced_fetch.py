#!/usr/bin/env python3
"""Test script for advanced fetch functionality."""

import asyncio
import sys
sys.path.insert(0, '/home/derek/dev/personal/nfl-v2/nfl_framework/src')

from nfl_analyzer.utils.advanced_fetch import advanced_fetch, basic_fetch


async def test_pro_football_reference():
    """Test fetching from pro-football-reference.com."""
    url = "https://www.pro-football-reference.com/years/2024/games.htm"
    
    print(f"Testing URL: {url}")
    print("-" * 60)
    
    # Test basic fetch first
    print("\n1. Testing BASIC fetch method...")
    try:
        content = await basic_fetch(url)
        print(f"✓ Basic fetch succeeded! Content length: {len(content)} bytes")
        if "2024 NFL Weekly League Schedule" in content:
            print("✓ Found expected content in response")
        else:
            print("⚠ Content fetched but expected text not found")
    except Exception as e:
        print(f"✗ Basic fetch failed: {e}")
    
    # Test advanced fetch
    print("\n2. Testing ADVANCED fetch method (with Playwright)...")
    try:
        content = await advanced_fetch(url)
        print(f"✓ Advanced fetch succeeded! Content length: {len(content)} bytes")
        
        # Check for some expected content
        if "2024 NFL" in content:
            print("✓ Found '2024 NFL' in content")
        if "Week 1" in content:
            print("✓ Found 'Week 1' in content")
        if "game_scores" in content or "scores" in content:
            print("✓ Found game scores table")
            
        # Save a sample to file for inspection
        with open("pfr_advanced_fetch_sample.html", "w") as f:
            f.write(content[:10000])  # Save first 10KB
        print("✓ Saved sample to pfr_advanced_fetch_sample.html")
        
    except Exception as e:
        print(f"✗ Advanced fetch failed: {e}")
        import traceback
        traceback.print_exc()


async def main():
    """Main test runner."""
    print("=" * 60)
    print("Testing Advanced Fetch with Pro Football Reference")
    print("=" * 60)
    
    await test_pro_football_reference()
    
    print("\n" + "=" * 60)
    print("Test complete!")


if __name__ == "__main__":
    asyncio.run(main())