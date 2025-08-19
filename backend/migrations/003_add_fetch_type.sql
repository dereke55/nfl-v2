-- Migration: Add fetch_type support to fetcher system
-- Description: Adds fetch_type field and related tables for tracking fetch strategy

-- Create enum types (for PostgreSQL)
-- For SQLite, these will be stored as strings
CREATE TYPE fetch_type AS ENUM ('simple', 'advanced', 'auto');
CREATE TYPE fetch_status AS ENUM ('pending', 'in_progress', 'completed', 'failed', 'retrying', 'skipped');

-- Create url_patterns table for fetch type rules
CREATE TABLE IF NOT EXISTS url_patterns (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    pattern VARCHAR(500) NOT NULL UNIQUE,
    fetch_type VARCHAR(20) NOT NULL DEFAULT 'simple',
    priority INTEGER DEFAULT 0,
    domain VARCHAR(255),
    description TEXT,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX ix_url_patterns_domain_priority ON url_patterns(domain, priority);

-- Create fetch_urls table
CREATE TABLE IF NOT EXISTS fetch_urls (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    url TEXT NOT NULL UNIQUE,
    fetch_type VARCHAR(20) NOT NULL DEFAULT 'auto',
    status VARCHAR(20) NOT NULL DEFAULT 'pending',
    priority INTEGER DEFAULT 0,
    retry_count INTEGER DEFAULT 0,
    max_retries INTEGER DEFAULT 3,
    headers JSON,
    timeout INTEGER,
    user_agent VARCHAR(500),
    parent_url_id INTEGER REFERENCES fetch_urls(id),
    depth INTEGER DEFAULT 0,
    response_status INTEGER,
    error_message TEXT,
    fetched_at TIMESTAMP,
    content_hash VARCHAR(64),
    pattern_id INTEGER REFERENCES url_patterns(id),
    metadata JSON,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CHECK (retry_count >= 0),
    CHECK (depth >= 0)
);

CREATE INDEX ix_fetch_urls_status_priority ON fetch_urls(status, priority);
CREATE INDEX ix_fetch_urls_parent_depth ON fetch_urls(parent_url_id, depth);

-- Create fetch_history table
CREATE TABLE IF NOT EXISTS fetch_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    url_id INTEGER NOT NULL REFERENCES fetch_urls(id),
    fetch_type VARCHAR(20) NOT NULL,
    status VARCHAR(20) NOT NULL,
    response_status INTEGER,
    error_message TEXT,
    duration_ms INTEGER,
    content_size INTEGER,
    extracted_urls_count INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX ix_fetch_history_url_created ON fetch_history(url_id, created_at);

-- Create fetch_queue table
CREATE TABLE IF NOT EXISTS fetch_queue (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    url_id INTEGER NOT NULL UNIQUE REFERENCES fetch_urls(id),
    priority INTEGER DEFAULT 0,
    scheduled_at TIMESTAMP,
    assigned_to VARCHAR(100),
    assigned_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX ix_fetch_queue_priority_scheduled ON fetch_queue(priority, scheduled_at);
CREATE INDEX ix_fetch_queue_assigned ON fetch_queue(assigned_to, assigned_at);

-- Insert default URL patterns
INSERT INTO url_patterns (pattern, fetch_type, priority, domain, description) VALUES
    ('*.pro-football-reference.com/*', 'advanced', 100, 'pro-football-reference.com', 'PFR requires advanced fetch'),
    ('*espn.com/nfl/game*', 'advanced', 90, 'espn.com', 'ESPN game pages need JS rendering'),
    ('*espn.com/nfl/player*', 'advanced', 90, 'espn.com', 'ESPN player pages need JS rendering'),
    ('*nfl.com/games/*', 'advanced', 85, 'nfl.com', 'NFL.com game pages'),
    ('*api.espn.com/*', 'simple', 95, 'api.espn.com', 'ESPN API endpoints'),
    ('*.json', 'simple', 80, NULL, 'JSON endpoints'),
    ('*/api/*', 'simple', 75, NULL, 'API endpoints'),
    ('*.html', 'auto', 50, NULL, 'HTML pages - auto detect');

-- Add trigger to update updated_at timestamp (SQLite version)
CREATE TRIGGER update_url_patterns_timestamp 
AFTER UPDATE ON url_patterns
BEGIN
    UPDATE url_patterns SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;

CREATE TRIGGER update_fetch_urls_timestamp 
AFTER UPDATE ON fetch_urls
BEGIN
    UPDATE fetch_urls SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;

CREATE TRIGGER update_fetch_history_timestamp 
AFTER UPDATE ON fetch_history
BEGIN
    UPDATE fetch_history SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;

CREATE TRIGGER update_fetch_queue_timestamp 
AFTER UPDATE ON fetch_queue
BEGIN
    UPDATE fetch_queue SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;