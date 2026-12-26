CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS nodes (
  id   bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  kind text NOT NULL,          -- service, api, field, table, column, event, adr, developer, library
  key  text NOT NULL UNIQUE,   -- stable id, e.g. field:oteldemo.AddItemRequest.user_id
  name text NOT NULL
);

CREATE TABLE IF NOT EXISTS edges (
  id         bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  src        bigint NOT NULL REFERENCES nodes(id) ON DELETE CASCADE,
  dst        bigint NOT NULL REFERENCES nodes(id) ON DELETE CASCADE,
  kind       text NOT NULL CHECK (kind IN
    ('CALLS','CONNECTS_TO','PRODUCES','CONSUMES','BELONGS_TO','HAS_FIELD','READS','WRITES','MAPS_TO')),
  file       text,
  line       int,
  confidence real NOT NULL DEFAULT 1.0 CHECK (confidence BETWEEN 0 AND 1),
  UNIQUE (src, dst, kind)
);
CREATE INDEX IF NOT EXISTS edges_src ON edges(src);
CREATE INDEX IF NOT EXISTS edges_dst ON edges(dst);

-- Direction a change travels, which is not always the direction of the arrow.
CREATE OR REPLACE VIEW impact_edges AS
  SELECT dst AS changed, src AS affected, kind, file, line, confidence
    FROM edges WHERE kind IN ('CALLS','CONSUMES','HAS_FIELD','READS','WRITES','CONNECTS_TO')
  UNION ALL
  SELECT src, dst, kind, file, line, confidence
    FROM edges WHERE kind IN ('BELONGS_TO','PRODUCES','MAPS_TO');

CREATE TABLE IF NOT EXISTS chunks (
  id        bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  node_id   bigint NOT NULL REFERENCES nodes(id) ON DELETE CASCADE,
  content   text NOT NULL,
  file      text NOT NULL,
  line      int NOT NULL,
  embedding halfvec(2048)
);
CREATE INDEX IF NOT EXISTS chunks_embedding ON chunks USING hnsw (embedding halfvec_cosine_ops);
