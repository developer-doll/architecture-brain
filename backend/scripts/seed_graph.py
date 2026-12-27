"""Load hand-written sample data into Neo4j. Safe to run repeatedly."""
import sys
from pathlib import Path

from neo4j import GraphDatabase

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.config import NEO4J_PASSWORD, NEO4J_URI, NEO4J_USER  # noqa: E402
from app.graph import CONSTRAINT, LABELS  # noqa: E402

NODES = [
    ("field", "field:AddItemRequest.user_id", "AddItemRequest.user_id"),
    ("api", "api:CartService.AddItem", "CartService.AddItem"),
    ("service", "service:cart", "cart"),
    ("service", "service:frontend", "frontend"),
]
EDGES = [
    ("api:CartService.AddItem", "HAS_FIELD", "field:AddItemRequest.user_id"),
    ("api:CartService.AddItem", "BELONGS_TO", "service:cart"),
    ("service:frontend", "CALLS", "api:CartService.AddItem"),
]

with GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD)) as driver:
    driver.execute_query(CONSTRAINT)
    for kind, key, name in NODES:
        # Labels and relationship types cannot be parameters; both come from fixed lists.
        driver.execute_query(
            f"MERGE (n:Entity {{key: $key}}) SET n:{LABELS[kind]}, n.kind = $kind, n.name = $name",
            key=key, kind=kind, name=name,
        )
    for src, rel, dst in EDGES:
        driver.execute_query(
            f"MATCH (s:Entity {{key: $src}}), (d:Entity {{key: $dst}}) "
            f"MERGE (s)-[r:{rel}]->(d) SET r.confidence = 0.5",
            src=src, dst=dst,
        )
    print(f"seeded {len(NODES)} nodes, {len(EDGES)} relationships")
