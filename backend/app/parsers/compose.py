"""Compose files + .env -> services, infrastructure and how they are wired.

CONNECTS_TO  a service uses infrastructure (changes to it affect the service)
LINKS_TO     a service is configured with another service's address
STARTS_AFTER compose start order
Impact analysis follows only CONNECTS_TO: real service-to-service calls come
from the source code (CALLS, Day 6), not from configuration.
"""
import re
from pathlib import Path

import yaml

from .model import INFRA, Graph

FILES = ["compose.yaml", "compose.full.yaml", "compose.agent.yaml", "compose.observability.yaml"]
VAR = re.compile(r"\$\{(\w+)(?::?-([^}]*))?\}")


def read_env(path: Path) -> dict:
    """name -> (value, line). Values may refer to earlier variables."""
    env = {}
    if not path.exists():
        return env
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name, value = line.split("=", 1)
        value = re.split(r"\s+#", value)[0].strip().strip('"')
        env[name.strip()] = (expand(value, env), number)
    return env


def expand(value: str, env: dict) -> str:
    return VAR.sub(lambda m: env.get(m.group(1), (m.group(2) or "",))[0], value)


def _get(node, key: str):
    """Value node for a key of a YAML mapping node, else None."""
    if isinstance(node, yaml.MappingNode):
        for k, v in node.value:
            if k.value == key:
                return v
    return None


def parse_compose(root: Path, graph: Graph) -> None:
    env = read_env(root / ".env")
    services = []  # (file, name, node)
    for file in FILES:
        path = root / file
        if not path.exists():
            continue
        tree = yaml.compose(path.read_text(encoding="utf-8"), Loader=yaml.SafeLoader)
        section = _get(tree, "services")
        if section is not None:
            services += [(file, key.value, value) for key, value in section.value]

    names = {name for _, name, _ in services}
    # A host name counts only as a whole address: "cart:7070", "Host=astronomy-db;".
    patterns = {n: re.compile(rf"(?:^|//|=|@|,){re.escape(n)}(?=$|[:/;,])") for n in names}

    for file, name, spec in services:
        source = graph.component(name)

        depends = _get(spec, "depends_on")
        if isinstance(depends, yaml.MappingNode):
            targets = [k for k, _ in depends.value]
        elif isinstance(depends, yaml.SequenceNode):
            targets = depends.value
        else:
            targets = []
        for item in targets:
            graph.edge(source, "STARTS_AFTER", graph.component(item.value),
                       file, item.start_mark.line + 1)

        environment = _get(spec, "environment")
        if isinstance(environment, yaml.SequenceNode):
            pairs = []
            for item in environment.value:
                key, sep, value = item.value.partition("=")
                value = expand(value, env) if sep else env.get(key, ("",))[0]
                pairs.append((key, value, item.start_mark.line + 1))
        elif isinstance(environment, yaml.MappingNode):
            pairs = [(k.value, expand(v.value, env), k.start_mark.line + 1)
                     for k, v in environment.value]
        else:
            pairs = []
        for key, value, line in pairs:
            for target, pattern in patterns.items():
                if target != name and pattern.search(value):
                    rel = "CONNECTS_TO" if target in INFRA else "LINKS_TO"
                    graph.edge(source, rel, graph.component(target), file, line, variable=key)
