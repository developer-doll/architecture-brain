"""Deterministic blast-radius traversal. The LLM explains results; it never picks them."""

# Keeps the best path per node; `path` stops cycles, max_depth bounds the walk.
IMPACT_SQL = """
WITH RECURSIVE walk AS (
    SELECT id, 0 AS depth, ARRAY[id] AS path, 1.0::real AS confidence,
           NULL::text AS via, NULL::text AS file, NULL::int AS line
      FROM nodes WHERE key = %(key)s
  UNION ALL
    SELECT e.affected, w.depth + 1, w.path || e.affected,
           LEAST(w.confidence, e.confidence), e.kind, e.file, e.line
      FROM walk w
      JOIN impact_edges e ON e.changed = w.id
     WHERE w.depth < %(max_depth)s AND NOT e.affected = ANY(w.path)
)
SELECT * FROM (
    SELECT DISTINCT ON (n.id) n.key, n.kind, n.name, w.depth, w.via, w.file, w.line, w.confidence
      FROM walk w JOIN nodes n ON n.id = w.id
     WHERE w.depth > 0
     ORDER BY n.id, w.confidence DESC, w.depth
) best
ORDER BY depth, key
"""
