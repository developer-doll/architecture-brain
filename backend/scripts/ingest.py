"""Parse a repository into Neo4j.

  python scripts/ingest.py /repo --only proto --reset   # Day 4
  python scripts/ingest.py /repo --reset                # everything
  add --dry-run to print counts without writing

--reset deletes all :Entity nodes first (including the hand-written seed data).
"""
import argparse
import sys
from collections import Counter
from itertools import groupby
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.graph import CONSTRAINT, LABELS  # noqa: E402
from app.parsers.model import Graph  # noqa: E402
from app.parsers.proto import parse_proto  # noqa: E402


def build(root: Path, only: str | None) -> Graph:
    graph = Graph()
    for path in sorted((root / "pb").glob("*.proto")):
        parse_proto(path, path.relative_to(root).as_posix(), graph)
    if only != "proto":
        from app.parsers.compose import parse_compose
        from app.parsers.manifests import parse_manifests
        parse_compose(root, graph)
        parse_manifests(root, graph)
    return graph


def write(graph: Graph, reset: bool) -> None:
    from neo4j import GraphDatabase

    from app.config import NEO4J_PASSWORD, NEO4J_URI, NEO4J_USER

    with GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD)) as driver:
        driver.execute_query(CONSTRAINT)
        if reset:
            driver.execute_query("MATCH (n:Entity) DETACH DELETE n")

        # Labels and relationship types cannot be parameters; both come from fixed lists.
        nodes = sorted((kind, key, name) for key, (kind, name) in graph.nodes.items())
        for kind, group in groupby(nodes, key=lambda n: n[0]):
            driver.execute_query(
                f"UNWIND $rows AS row MERGE (n:Entity {{key: row.key}}) "
                f"SET n:{LABELS[kind]}, n.kind = $kind, n.name = row.name",
                rows=[{"key": key, "name": name} for _, key, name in group], kind=kind,
            )
        edges = sorted(graph.edges.items(), key=lambda e: e[0][1])
        for rel, group in groupby(edges, key=lambda e: e[0][1]):
            driver.execute_query(
                f"UNWIND $rows AS row "
                f"MATCH (s:Entity {{key: row.src}}), (d:Entity {{key: row.dst}}) "
                f"MERGE (s)-[r:{rel}]->(d) SET r += row.props",
                rows=[{"src": s, "dst": d, "props": props} for (s, _, d), props in group],
            )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("repo", type=Path)
    parser.add_argument("--only", choices=["proto"])
    parser.add_argument("--reset", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    if not (args.repo / "pb").is_dir():
        sys.exit(f"no pb folder in {args.repo}: is the repository mounted there?")
    graph = build(args.repo, args.only)
    print("nodes:", dict(sorted(Counter(k for k, _ in graph.nodes.values()).items())))
    print("relationships:", dict(sorted(Counter(r for _, r, _ in graph.edges).items())))
    if not args.dry_run:
        write(graph, args.reset)
        print("written to Neo4j")


if __name__ == "__main__":
    main()
