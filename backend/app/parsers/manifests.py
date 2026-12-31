"""Dependency files under src/<service>/ -> (service)-[:DEPENDS_ON]->(library).

Only direct, non-test dependencies.
"""
import json
import re
import tomllib
from pathlib import Path

from .model import Graph

SKIP = {"node_modules", "vendor", "tests", "test", "bin", "obj", "target", "build", "deps", "_build"}


def _line_of(lines: list, needle: str) -> int:
    return next((n for n, line in enumerate(lines, 1) if needle in line), 1)


def _go(text, lines):
    in_block = False
    for n, line in enumerate(lines, 1):
        s = line.strip()
        if s.startswith("require ("):
            in_block = True
        elif in_block and s == ")":
            in_block = False
        elif (in_block or s.startswith("require ")) and "// indirect" not in s:
            parts = s.removeprefix("require ").split()
            if len(parts) >= 2:
                yield "go", parts[0], n


def _json_manifest(ecosystem, section):
    def parse(text, lines):
        for name in json.loads(text).get(section, {}):
            if ecosystem == "composer" and "/" not in name:  # php, ext-*
                continue
            yield ecosystem, name, _line_of(lines, f'"{name}"')
    return parse


def _csproj(text, lines):
    for n, line in enumerate(lines, 1):
        if m := re.search(r'<PackageReference\s+Include="([^"]+)"', line):
            yield "nuget", m.group(1), n


def _pip(text, lines):
    for n, line in enumerate(lines, 1):
        if m := re.match(r"([A-Za-z0-9][\w.-]*)\s*(?:\[[^\]]*\])?\s*(?:[=<>~!;@]|$)", line):
            yield "pypi", m.group(1).lower(), n


def _gradle(text, lines):
    """One declaration may run over several lines, each ending with a comma.
    Test dependencies and `constraints { }` (version pins) are skipped."""
    start = re.compile(r"\s*(?:implementation|api|runtimeOnly)\b")
    coordinate = re.compile(r"""['"]([\w.-]+:[\w.-]+)""")
    declaring, skip_depth = False, 0
    for n, line in enumerate(lines, 1):
        code = line.split("//")[0].rstrip()
        if skip_depth or re.match(r"\s*constraints\s*\{", code):
            skip_depth += code.count("{") - code.count("}")
            continue
        if start.match(code) or declaring:
            for match in coordinate.finditer(code):
                yield "maven", match.group(1), n
            declaring = code.endswith(",")


def _cargo(text, lines):
    for name in tomllib.loads(text).get("dependencies", {}):
        yield "cargo", name, next((n for n, l in enumerate(lines, 1)
                                   if re.match(rf"{re.escape(name)}\s*=", l)), 1)


def _gemfile(text, lines):
    for n, line in enumerate(lines, 1):
        if m := re.match(r"""\s*gem\s+['"]([\w-]+)['"]""", line):
            yield "gem", m.group(1), n


def _mix(text, lines):
    for n, line in enumerate(lines, 1):
        m = re.match(r"\s*\{:(\w+),", line)
        if m and "only: :test" not in line:
            yield "hex", m.group(1), n


def _parser_for(path: Path):
    by_name = {"go.mod": _go, "Cargo.toml": _cargo, "Gemfile": _gemfile, "mix.exs": _mix,
               "build.gradle": _gradle, "build.gradle.kts": _gradle,
               "package.json": _json_manifest("npm", "dependencies"),
               "composer.json": _json_manifest("composer", "require"),
               "requirements.in": _pip}
    if path.name in by_name:
        return by_name[path.name]
    if path.suffix == ".csproj":
        return _csproj
    # requirements.txt generated from requirements.in also lists indirect packages.
    if path.name == "requirements.txt" and not path.with_suffix(".in").exists():
        return _pip
    return None


def parse_manifests(root: Path, graph: Graph) -> None:
    for path in sorted((root / "src").rglob("*")):
        parts = path.relative_to(root).parts

        if len(parts) < 3 or SKIP & set(parts[2:-1]) or not path.is_file():
            continue

        parser = _parser_for(path)

        if parser is None:
            continue

        text = path.read_text(
            encoding="utf-8-sig",
            errors="replace"
        )

        owner = graph.component(parts[1])
        rel_path = "/".join(parts)

        for ecosystem, name, line in parser(text, text.splitlines()):
            graph.edge(
                owner,
                "DEPENDS_ON",
                graph.node("library", f"{ecosystem}:{name}"),
                rel_path,
                line
            )
