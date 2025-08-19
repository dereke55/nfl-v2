-- Migration: Add fetch_history table for tracking all HTTP fetch operations
-- This table records every fetch attempt with comprehensive metadata

-- Drop table if exists (for development)
DROP TABLE IF EXISTS fetch_history;

-- Create fetch_history table
CREATE TABLE fetch_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    url TEXT NOT NULL,
    domain TEXT NOT NULL,
    path TEXT,
    query_params TEXT,
    method VARCHAR(10) DEFAULT 'GET',
    status VARCHAR(20) NOT NULL CHECK(status IN ('success', 'failed', 'cached', 'pending')),
    status_code INTEGER,
    content_type VARCHAR(100),
    content_length INTEGER,
    content_hash VARCHAR(64), -- SHA-256 hash of content
    cache_path TEXT,
    headers TEXT, -- JSON string
    error_message TEXT,
    fetch_duration_ms INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    fetched_at TIMESTAMP,
    expires_at TIMESTAMP,
    retry_count INTEGER DEFAULT 0,
    user_agent TEXT,
    source_module VARCHAR(50) -- which source/module requested this
);

-- Create indexes for common queries
CREATE INDEX idx_fetch_history_url ON fetch_history(url);
CREATE INDEX idx_fetch_history_domain ON fetch_history(domain);
CREATE INDEX idx_fetch_history_status ON fetch_history(status);
CREATE INDEX idx_fetch_history_fetched_at ON fetch_history(fetched_at);
CREATE INDEX idx_fetch_history_source_module ON fetch_history(source_module);
CREATE INDEX idx_fetch_history_created_at ON fetch_history(created_at);

-- Create a composite index for URL lookups with status
CREATE INDEX idx_fetch_history_url_status ON fetch_history(url, status);