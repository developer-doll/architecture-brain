"""What every parser produces: nodes and edges, each edge with its evidence."""
from dataclasses import dataclass, field

# Compose services that are infrastructure rather than application code.
INFRA = {"kafka", "astronomy-db", "valkey-cart", "otel-collector", "jaeger",
         "grafana", "prometheus", "opensearch", "flagd"}
# Source folders whose compose service has a different name.
DIR_ALIASES = {"postgresql": "astronomy-db"}


@dataclass
class Graph:
    nodes: dict = field(default_factory=dict)  # key -> (kind, name)
    edges: dict = field(default_factory=dict)  # (src, type, dst) -> properties

    def node(self, kind: str, name: str) -> str:
        key = f"{kind}:{name}"
        self.nodes.setdefault(key, (kind, name))
        return key

    def component(self, name: str) -> str:
        """A compose service or source folder, as service or infrastructure."""
        name = DIR_ALIASES.get(name, name)
        return self.node("infrastructure" if name in INFRA else "service", name)

    def edge(self, src: str, rel: str, dst: str, file: str, line: int, **extra) -> None:
        # The first evidence found wins.
        self.edges.setdefault((src, rel, dst),
                              {"file": file, "line": line, "confidence": 1.0, **extra})
