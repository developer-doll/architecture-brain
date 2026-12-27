-- The graph now lives in Neo4j, so code chunks point at a node by its key.
ALTER TABLE chunks ADD COLUMN IF NOT EXISTS node_key text;
ALTER TABLE chunks ALTER COLUMN node_id DROP NOT NULL;
CREATE INDEX IF NOT EXISTS chunks_node_key ON chunks(node_key);
