#!/usr/bin/env python3
"""Test URL filtering logic with pro-football-reference URLs."""

import re
from typing import List

# Sample URLs from pro-football-reference.com
sample_urls = [
    "https://www.pro-football-reference.com/boxscores/202409050kan.htm",
    "https://www.pro-football-reference.com/boxscores/202409080buf.htm",
    "https://www.pro-football-reference.com/years/2024/games.htm",
    "https://www.pro-football-reference.com/years/2024/draft.htm",
    "https://www.pro-football-reference.com/teams/buf/2024.htm",
    "https://www.pro-football-reference.com/players/A/AlleJo00.htm",
    "https://www.pro-football-reference.com/play-index/draft-finder.cgi",
    "https://www.pro-football-reference.com/play-index/psl_finder.cgi",
    "https://www.pro-football-reference.com/fantasy/2024/",
    "https://www.pro-football-reference.com/years/2024/injuries.htm",
    "https://www.pro-football-reference.com/years/2024/roster.htm",
]


def filter_urls(urls: List[str], include_patterns: str = "", exclude_patterns: str = "") -> List[str]:
    """Filter URLs based on include/exclude patterns (mimics the UI logic)."""
    filtered = list(urls)
    
    # Apply include filters
    if include_patterns.strip():
        patterns = [p.strip() for p in include_patterns.split(',') if p.strip()]
        if patterns:
            filtered = [url for url in filtered if any(
                re.search(pattern.replace('*', '.*'), url, re.IGNORECASE)
                for pattern in patterns
            )]
    
    # Apply exclude filters
    if exclude_patterns.strip():
        patterns = [p.strip() for p in exclude_patterns.split(',') if p.strip()]
        if patterns:
            filtered = [url for url in filtered if not any(
                re.search(pattern.replace('*', '.*'), url, re.IGNORECASE)
                for pattern in patterns
            )]
    
    return filtered


def test_filter(name: str, include: str, exclude: str):
    """Test a specific filter configuration."""
    print(f"\n{'='*60}")
    print(f"Test: {name}")
    print(f"Include: {include or '(none)'}")
    print(f"Exclude: {exclude or '(none)'}")
    print("-" * 60)
    
    filtered = filter_urls(sample_urls, include, exclude)
    
    print(f"Results: {len(filtered)} of {len(sample_urls)} URLs matched")
    for url in filtered:
        # Extract the meaningful part of the URL
        parts = url.replace("https://www.pro-football-reference.com/", "")
        print(f"  ✓ {parts}")
    
    # Show what was filtered out
    filtered_out = [url for url in sample_urls if url not in filtered]
    if filtered_out:
        print(f"\nFiltered out:")
        for url in filtered_out:
            parts = url.replace("https://www.pro-football-reference.com/", "")
            print(f"  ✗ {parts}")


def main():
    """Run various filter tests."""
    print("Testing URL Filtering Logic")
    print("=" * 60)
    print(f"Total sample URLs: {len(sample_urls)}")
    
    # Test 1: Box scores only
    test_filter(
        "Box Scores Only",
        include="*boxscore*",
        exclude=""
    )
    
    # Test 2: Games and scores
    test_filter(
        "Games & Scores",
        include="*game*, *boxscore*",
        exclude=""
    )
    
    # Test 3: Players and rosters
    test_filter(
        "Players & Rosters",
        include="*player*, *roster*",
        exclude=""
    )
    
    # Test 4: No CGI/Draft/Fantasy
    test_filter(
        "No CGI/Draft/Fantasy",
        include="",
        exclude="*.cgi, *draft*, *fantasy*"
    )
    
    # Test 5: Complex filter - boxscores but not from specific teams
    test_filter(
        "Boxscores excluding Buffalo games",
        include="*boxscore*",
        exclude="*buf*"
    )
    
    # Test 6: Year 2024 pages only, no injuries or draft
    test_filter(
        "2024 pages (no injuries/draft)",
        include="*/2024/*",
        exclude="*injuries*, *draft*"
    )


if __name__ == "__main__":
    main()