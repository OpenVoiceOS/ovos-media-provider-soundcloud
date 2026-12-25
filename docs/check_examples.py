#!/usr/bin/env python3
"""Compare the tables of the README and docs/ with the source files. Standard library only."""
import ast
import json
import re
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PACKAGE = ROOT / "ovos_media_provider_soundcloud"
# read by ovos-plugin-manager, not by this package
LOADER_KEYS = {"enabled"}
# tags with no folder of their own, and the folder that the pages give them
NEAREST = {"pt-BR": "pt-PT", "es-CO": "es-ES"}
UNSUPPORTED = ["kab", "hi-IN", "bn-IN", "mwr"]
errors = []


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def check(what, documented, source):
    if documented != source:
        errors.append(f"{what}: docs {documented!r}, source {source!r}")
    print(f"compared {what}")


def table(path, header):
    """The rows of the table in ``path`` whose first header cell is ``header``."""
    rows, inside = [], False
    for line in read(path).splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if not line.startswith("|"):
            inside = False
        elif cells[0] == header:
            inside = True
        elif inside and not set(cells[0]) <= {"-"}:
            rows.append(cells)
    if not rows:
        errors.append(f"{path}: no table {header}")
    return rows


def bare(cell):
    return cell.strip("`")


source = read("ovos_media_provider_soundcloud/__init__.py")
tree = ast.parse(source)
nodes = list(ast.walk(tree))

# configuration keys that the plugin reads, and their defaults
defaults = {}
for node in nodes:
    if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
            and node.func.attr == "get" and ast.unparse(node.func.value) == "self.config"):
        key, default = (ast.literal_eval(a) for a in node.args)
        defaults[key] = default
rows = {bare(r[0]): json.loads(bare(r[1])) for r in table("README.md", "Key")}
check("config table", {k: v for k, v in rows.items() if k not in LOADER_KEYS}, defaults)

# the mycroft.conf block uses the entry point name and the same defaults
entry_points = tomllib.loads(read("pyproject.toml"))["project"]["entry-points"]["opm.media.provider"]
block = json.loads(re.search(r"```json\n(.*?)```", read("README.md"), re.S).group(1))
check("entry point names in the config block", sorted(block["media_providers"]), sorted(entry_points))
for name, settings in block["media_providers"].items():
    check(f"config block of {name}", settings, rows)

# call signature
cls = next(n for n in nodes if isinstance(n, ast.ClassDef))
search = next(n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == "search")
signature = re.search(r"```python\n(search\(.*?\))\n```", read("docs/results.md"), re.S)
documented = ast.parse(f"def {signature.group(1)}: pass").body[0].args
for field in ("args", "kwonlyargs"):
    wanted = [a.arg for a in getattr(search.args, field) if a.arg != "self"]
    check(f"signature {field}", [a.arg for a in getattr(documented, field)], wanted)

# constants
constants = {n.targets[0].id: n.value.value for n in tree.body
             if isinstance(n, ast.Assign) and isinstance(n.value, ast.Constant)}
for row in table("docs/results.md", "Constant"):
    check(bare(row[0]), float(bare(row[1])), constants.get(bare(row[0])))
check("weight of a title or a name alone", "0.9" in read("docs/results.md"), "0.9 * alone" in source)
check("penalty of the second text", "0.01" in read("docs/results.md"), "i / 100" in source)

# languages and their words
words = {}
for voc in sorted(PACKAGE.glob("locale/*/soundcloud.voc")):
    lines = voc.read_text(encoding="utf-8").split("\n")
    match = re.fullmatch(r"\((.*?)\) \(soundcloud\|sound cloud\)", lines[0])
    check(f"name alone in {voc.parent.name}", ["soundcloud"], [w for w in lines[1:] if w])
    words[voc.parent.name] = match.group(1).split("|")
language_rows = table("docs/search.md", "Language")
for language, cell, folder in language_rows:
    if language in UNSUPPORTED:
        check(f"row {language}", (cell, folder, language in words), ("not supported", "en-US", False))
        continue
    expected = NEAREST.get(language, language)
    check(f"row {language}", (folder, cell.split(", ")), (expected, words.get(expected)))
check("languages in the table", sorted(r[0] for r in language_rows),
      sorted([*words, *NEAREST, *UNSUPPORTED]))

# example requests against the cases of the test
cases = {}
for node in ast.walk(ast.parse(read("test/test_spoken_requests.py"))):
    if (isinstance(node, ast.Call) and ast.unparse(node.func).endswith("parametrize")
            and ast.literal_eval(node.args[0]) == "lang,title,query"):
        for lang, title, query in ast.literal_eval(node.args[1]):
            cases[title, lang] = query
for title, lang, text in table("docs/search.md", "Request title"):
    key = (bare(title), lang)
    documented = None if text == "no search" else bare(text)
    check(f"request {key}", (key in cases, documented), (True, cases.get(key)))

for error in errors:
    print(f"DIFFERENCE {error}", file=sys.stderr)
sys.exit(1 if errors else 0)
