-- Postgres Schema with pgvector for Datasheet Spec Assistant

CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- 1. Documents Metadata
CREATE TABLE IF NOT EXISTS documents (
    id UUID PRIMARY KEY,
    filename TEXT NOT NULL,
    part_number TEXT,
    manufacturer TEXT,
    title TEXT,
    revision TEXT,
    page_count INT NOT NULL,
    used_ocr BOOLEAN NOT NULL DEFAULT FALSE,
    uploaded_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 2. Pages
CREATE TABLE IF NOT EXISTS pages (
    id UUID PRIMARY KEY,
    document_id UUID REFERENCES documents(id) ON DELETE CASCADE,
    page_number INT NOT NULL,
    raw_text TEXT,
    image_path TEXT
);

-- 3. Tables
CREATE TABLE IF NOT EXISTS tables (
    id UUID PRIMARY KEY,
    document_id UUID REFERENCES documents(id) ON DELETE CASCADE,
    page_number INT NOT NULL,
    title TEXT,
    rows_json JSONB NOT NULL,
    markdown TEXT NOT NULL,
    bbox JSONB
);

-- 4. Chunks (Unified Vector + FTS)
CREATE TABLE IF NOT EXISTS chunks (
    id UUID PRIMARY KEY,
    document_id UUID REFERENCES documents(id) ON DELETE CASCADE,
    page_number INT NOT NULL,
    source_type TEXT NOT NULL CHECK (source_type IN ('table', 'prose')),
    table_id UUID REFERENCES tables(id) ON DELETE CASCADE,
    content TEXT NOT NULL,
    embedding vector(1536),
    tsv tsvector
);

-- 5. Specs Table (Normalised SI units + Conditions + Ranges)
CREATE TABLE IF NOT EXISTS specs (
    id UUID PRIMARY KEY,
    document_id UUID REFERENCES documents(id) ON DELETE CASCADE,
    table_id UUID REFERENCES tables(id) ON DELETE CASCADE,
    page_number INT NOT NULL,
    name TEXT NOT NULL,
    value_raw TEXT,
    unit_raw TEXT,
    value_si NUMERIC,
    unit_si TEXT,
    min_value_si NUMERIC,
    max_value_si NUMERIC,
    condition TEXT
);

-- Indexes
CREATE INDEX IF NOT EXISTS idx_pages_doc ON pages(document_id);
CREATE INDEX IF NOT EXISTS idx_tables_doc ON tables(document_id);
CREATE INDEX IF NOT EXISTS idx_chunks_doc ON chunks(document_id);
CREATE INDEX IF NOT EXISTS idx_specs_doc ON specs(document_id);
CREATE INDEX IF NOT EXISTS idx_specs_si ON specs(name, value_si);
