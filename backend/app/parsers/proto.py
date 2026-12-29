"""Proto files -> APIs, fields and the service that owns each API.

Handles top-level service and message blocks. Messages declared inside other
messages are not supported (the demo has none).
"""
import re
from pathlib import Path

from .model import Graph

BLOCK = re.compile(r"\b(service|message)\s+(\w+)\s*\{")
RPC = re.compile(r"\brpc\s+(\w+)\s*\(\s*(?:stream\s+)?([\w.]+)\s*\)\s*returns\s*\(\s*(?:stream\s+)?([\w.]+)\s*\)")
FIELD = re.compile(r"(?:repeated\s+|optional\s+)?(map\s*<[^>]+>|[\w.]+)\s+(\w+)\s*=\s*\d+")


def _blank_comments(text: str) -> str:
    """Remove comments but keep every newline, so line numbers stay correct."""
    return re.sub(r"/\*.*?\*/|//[^\n]*",
                  lambda m: "\n" * m.group().count("\n"), text, flags=re.S)


def _blocks(text: str):
    for match in BLOCK.finditer(text):
        depth, pos = 1, match.end()
        while depth and pos < len(text):
            depth += {"{": 1, "}": -1}.get(text[pos], 0)
            pos += 1
        yield match.group(1), match.group(2), match.end(), text[match.end():pos - 1]


def _line(text: str, pos: int) -> int:
    return text.count("\n", 0, pos) + 1


def service_name(proto_service: str) -> str:
    """ProductCatalogService -> product-catalog (the compose service name)."""
    base = proto_service.removesuffix("Service")
    return re.sub(r"(?<!^)(?=[A-Z])", "-", base).lower()


def parse_proto(path: Path, rel_path: str, graph: Graph) -> None:
    text = _blank_comments(path.read_text(encoding="utf-8"))
    messages, services = {}, []
    for kind, name, start, body in _blocks(text):
        if kind == "message":
            messages[name] = [(m.group(2), m.group(1), _line(text, start + m.start()))
                              for m in FIELD.finditer(body)]
        else:
            services.append((name, start, body))

    def fields_of(message: str, seen: set):
        """Fields of a message and of every message nested in it by type."""
        if message in seen:
            return
        seen.add(message)
        for field_name, type_name, line in messages.get(message, []):
            yield f"{message}.{field_name}", line
            yield from fields_of(type_name.split(".")[-1], seen)

    for name, start, body in services:
        owner = graph.component(service_name(name))
        for rpc in RPC.finditer(body):
            api = graph.node("api", f"{name}.{rpc.group(1)}")
            graph.edge(api, "BELONGS_TO", owner, rel_path, _line(text, start + rpc.start()))
            for io, message in (("request", rpc.group(2)), ("response", rpc.group(3))):
                for field_name, line in fields_of(message.split(".")[-1], set()):
                    graph.edge(api, "HAS_FIELD", graph.node("field", field_name),
                               rel_path, line, io=io)
