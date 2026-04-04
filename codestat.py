#!/usr/bin/env python3
"""codestat - Source code statistics and complexity metrics.

Count lines, measure complexity, analyze languages. Zero dependencies.
"""

import argparse
import os
import re
import sys
from collections import defaultdict


LANG_MAP = {
    ".py": "Python", ".js": "JavaScript", ".ts": "TypeScript", ".jsx": "JSX",
    ".tsx": "TSX", ".rb": "Ruby", ".go": "Go", ".rs": "Rust", ".c": "C",
    ".h": "C Header", ".cpp": "C++", ".java": "Java", ".kt": "Kotlin",
    ".swift": "Swift", ".cs": "C#", ".php": "PHP", ".sh": "Shell",
    ".bash": "Bash", ".zsh": "Zsh", ".lua": "Lua", ".r": "R",
    ".sql": "SQL", ".html": "HTML", ".css": "CSS", ".scss": "SCSS",
    ".md": "Markdown", ".json": "JSON", ".yaml": "YAML", ".yml": "YAML",
    ".toml": "TOML", ".xml": "XML", ".zig": "Zig", ".nim": "Nim",
    ".ex": "Elixir", ".erl": "Erlang", ".hs": "Haskell", ".ml": "OCaml",
    ".dart": "Dart", ".vue": "Vue", ".svelte": "Svelte",
}

COMMENT_SINGLE = {
    "Python": "#", "Ruby": "#", "Shell": "#", "Bash": "#", "Zsh": "#",
    "R": "#", "YAML": "#", "TOML": "#", "Elixir": "#", "Nim": "#",
}

SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build", ".next"}


def classify(path):
    ext = os.path.splitext(path)[1].lower()
    return LANG_MAP.get(ext)


def count_file(path):
    try:
        with open(path, "r", errors="ignore") as f:
            lines = f.readlines()
    except OSError:
        return None
    total = len(lines)
    blank = sum(1 for l in lines if not l.strip())
    code = total - blank
    return {"total": total, "code": code, "blank": blank, "path": path}


def cyclomatic(path):
    """Estimate cyclomatic complexity for Python/JS files."""
    try:
        text = open(path, "r", errors="ignore").read()
    except OSError:
        return []
    ext = os.path.splitext(path)[1]
    if ext == ".py":
        pattern = r'^\s*def\s+(\w+)'
        branch = r'\b(if|elif|for|while|except|and|or)\b'
    elif ext in (".js", ".ts", ".jsx", ".tsx"):
        pattern = r'(?:function\s+(\w+)|(\w+)\s*[=:]\s*(?:async\s+)?(?:function|\([^)]*\)\s*=>))'
        branch = r'\b(if|else if|for|while|catch|&&|\|\||\?)\b'
    else:
        return []

    functions = []
    current_func = None
    current_lines = []
    indent = 0

    for line in text.split("\n"):
        m = re.search(pattern, line)
        if m:
            if current_func:
                cc = 1 + len(re.findall(branch, "\n".join(current_lines)))
                functions.append({"name": current_func, "complexity": cc})
            current_func = m.group(1) or (m.group(2) if m.lastindex >= 2 else "anonymous")
            current_lines = [line]
        elif current_func:
            current_lines.append(line)

    if current_func:
        cc = 1 + len(re.findall(branch, "\n".join(current_lines)))
        functions.append({"name": current_func, "complexity": cc})

    return functions


def scan(path, max_depth=None):
    results = defaultdict(lambda: {"files": 0, "total": 0, "code": 0, "blank": 0})
    all_files = []
    root_depth = path.rstrip(os.sep).count(os.sep)

    for dirpath, dirs, files in os.walk(path):
        depth = dirpath.rstrip(os.sep).count(os.sep) - root_depth
        if max_depth and depth >= max_depth:
            dirs.clear()
            continue
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not d.startswith(".")]

        for f in files:
            full = os.path.join(dirpath, f)
            lang = classify(f)
            if not lang:
                continue
            stats = count_file(full)
            if not stats:
                continue
            results[lang]["files"] += 1
            results[lang]["total"] += stats["total"]
            results[lang]["code"] += stats["code"]
            results[lang]["blank"] += stats["blank"]
            all_files.append((lang, stats))

    return dict(results), all_files


def cmd_count(args):
    results, _ = scan(args.path or ".", args.depth)
    if not results:
        print("No source files found.")
        return

    print(f"{'Language':<15} {'Files':>6} {'Code':>8} {'Blank':>7} {'Total':>8}")
    print("-" * 50)
    totals = {"files": 0, "code": 0, "blank": 0, "total": 0}
    for lang, stats in sorted(results.items(), key=lambda x: -x[1]["code"]):
        print(f"{lang:<15} {stats['files']:>6} {stats['code']:>8} {stats['blank']:>7} {stats['total']:>8}")
        for k in totals:
            totals[k] += stats[k]
    print("-" * 50)
    print(f"{'TOTAL':<15} {totals['files']:>6} {totals['code']:>8} {totals['blank']:>7} {totals['total']:>8}")


def cmd_complexity(args):
    path = args.path or "."
    all_funcs = []
    for root, dirs, files in os.walk(path):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for f in files:
            full = os.path.join(root, f)
            if classify(f) in ("Python", "JavaScript", "TypeScript"):
                funcs = cyclomatic(full)
                for func in funcs:
                    func["file"] = os.path.relpath(full, path)
                all_funcs.extend(funcs)

    all_funcs.sort(key=lambda x: -x["complexity"])
    n = args.top or 20
    print(f"{'CC':>4}  {'Function':<30}  File")
    print("-" * 70)
    for func in all_funcs[:n]:
        risk = "🔴" if func["complexity"] > 10 else "🟡" if func["complexity"] > 5 else "🟢"
        print(f"{func['complexity']:>4}  {func['name']:<30}  {func['file']}  {risk}")


def cmd_top(args):
    _, all_files = scan(args.path or ".", args.depth)
    all_files.sort(key=lambda x: -x[1]["code"])
    n = args.count or 20
    print(f"{'Lines':>7}  {'Language':<12}  File")
    print("-" * 60)
    for lang, stats in all_files[:n]:
        print(f"{stats['code']:>7}  {lang:<12}  {stats['path']}")


def main():
    p = argparse.ArgumentParser(description="Source code statistics")
    sub = p.add_subparsers(dest="cmd")

    cp = sub.add_parser("count", help="Count lines by language")
    cp.add_argument("path", nargs="?", default=".")
    cp.add_argument("-d", "--depth", type=int)

    xp = sub.add_parser("complexity", help="Cyclomatic complexity")
    xp.add_argument("path", nargs="?", default=".")
    xp.add_argument("-n", "--top", type=int, default=20)

    tp = sub.add_parser("top", help="Largest files")
    tp.add_argument("path", nargs="?", default=".")
    tp.add_argument("-n", "--count", type=int, default=20)
    tp.add_argument("-d", "--depth", type=int)

    args = p.parse_args()
    if not args.cmd:
        p.print_help()
        sys.exit(1)
    {"count": cmd_count, "complexity": cmd_complexity, "top": cmd_top}[args.cmd](args)


if __name__ == "__main__":
    main()
