-- Runs once, on first start with an empty volume. pgvector is installed in
-- the image but must be enabled per database.
CREATE EXTENSION IF NOT EXISTS vector;
