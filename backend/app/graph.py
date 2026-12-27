"""Graph model and blast-radius query. The LLM explains results; it never picks them.

Every node is (:Entity {key, kind, name}) plus a label such as :Service or :Field.
"""

# A change travels against these arrows (change the target, the source is affected) ...
REVERSE = ["CALLS", "CONSUMES", "HAS_FIELD", "READS", "WRITES", "CONNECTS_TO",
           "DEPENDS_ON", "OWNS", "GOVERNS"]
# ... and along these (change the source, the target is affected).
FORWARD = ["BELONGS_TO", "PRODUCES", "MAPS_TO"]

LABELS = {"service": "Service", "api": "Api", "field": "Field", "database": "Database",
          "table": "Table", "column": "Column", "event": "Event", "library": "Library",
          "developer": "Developer", "infrastructure": "Infrastructure", "decision": "Decision"}

CONSTRAINT = "CREATE CONSTRAINT entity_key IF NOT EXISTS FOR (n:Entity) REQUIRE n.key IS UNIQUE"


def impact_query(max_depth: int) -> str:
    # Cypher cannot take a path length as a parameter, so only a checked int is inserted.
    depth = int(max_depth)
    if not 1 <= depth <= 10:
        raise ValueError("max_depth must be between 1 and 10")
    return f"""
MATCH (start:Entity {{key: $key}})
MATCH path = (start)
  ((a)-[r]-(b) WHERE (type(r) IN $reverse AND endNode(r) = a)
                  OR (type(r) IN $forward AND startNode(r) = a)){{1,{depth}}}
  (n:Entity)
WHERE n <> start
WITH n, path,
     reduce(c = 1.0, x IN relationships(path) |
            CASE WHEN x.confidence < c THEN x.confidence ELSE c END) AS confidence
ORDER BY confidence DESC, length(path)
WITH n, collect({{depth: length(path), confidence: confidence,
                 last: last(relationships(path))}})[0] AS best
RETURN n.key AS key, n.kind AS kind, n.name AS name, best.depth AS depth,
       type(best.last) AS via, best.last.file AS file, best.last.line AS line,
       best.confidence AS confidence
ORDER BY depth, key
"""
