-- One edge can be proven by several places in the code.
CREATE TABLE IF NOT EXISTS evidence (
  id      bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  edge_id bigint NOT NULL REFERENCES edges(id) ON DELETE CASCADE,
  file    text NOT NULL,
  line    int  NOT NULL CHECK (line > 0),
  snippet text,
  UNIQUE (edge_id, file, line)
);
