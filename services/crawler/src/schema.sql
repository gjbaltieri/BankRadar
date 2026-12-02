CREATE SCHEMA IF NOT EXISTS bankradar;

CREATE TABLE IF NOT EXISTS bankradar.articles (
    id SERIAL PRIMARY KEY,
    title VARCHAR(500) NOT NULL,
    url TEXT NOT NULL UNIQUE,
    source VARCHAR(255) NOT NULL,
    collected_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

ALTER TABLE bankradar.articles
ADD COLUMN IF NOT EXISTS published_at TIMESTAMP,
ADD COLUMN IF NOT EXISTS estimated_date BOOLEAN NOT NULL DEFAULT TRUE,
ADD COLUMN IF NOT EXISTS body_unavailable BOOLEAN NOT NULL DEFAULT FALSE,
ADD COLUMN IF NOT EXISTS read_attempts INTEGER NOT NULL DEFAULT 0,
ADD COLUMN IF NOT EXISTS body_read_at TIMESTAMP;

CREATE TABLE IF NOT EXISTS bankradar.mentions (
    id SERIAL PRIMARY KEY,
    article_id INTEGER NOT NULL
        REFERENCES bankradar.articles(id) ON DELETE CASCADE,
    bank VARCHAR(100) NOT NULL,
    level VARCHAR(20) NOT NULL
        CHECK (level IN ('destaque', 'citacao')),
    body_occurrences INTEGER NOT NULL DEFAULT 0,

    UNIQUE (article_id, bank)
);

CREATE INDEX IF NOT EXISTS idx_mentions_bank
ON bankradar.mentions(bank);
