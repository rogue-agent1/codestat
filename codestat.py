#!/usr/bin/env python3
"""codestat - Codebase statistics and health metrics.

One file. Zero deps. Know your codebase.

Usage:
  codestat.py .                       → full codebase report
  codestat.py . --json                → JSON output
  codestat.py . --top 20              → top 20 largest files
  codestat.py . --ext .py             → filter by extension
"""

import argparse
import json
import os
import re
import sys

SKIP_DIRS = {".git", "__pycache__", "node_modules", ".venv", "venv", "dist",
             "build", ".tox", ".mypy_cache", ".pytest_cache", ".eggs", "target"}

LANG_MAP = {
    ".py": "Python", ".js": "JavaScript", ".ts": "TypeScript", ".jsx": "React",
    ".tsx": "React TS", ".go": "Go", ".rs": "Rust", ".rb": "Ruby", ".java": "Java",
    ".c": "C", ".cpp": "C++", ".h": "C Header", ".cs": "C#", ".swift": "Swift",
    ".kt": "Kotlin", ".php": "PHP", ".lua": "Lua", ".sh": "Shell", ".bash": "Shell",
    ".sql": "SQL", ".html": "HTML", ".css": "CSS", ".scss": "SCSS",
    ".md": "Markdown", ".json": "JSON", ".yaml": "YAML", ".yml": "YAML",
    ".toml": "TOML", ".xml": "XML", ".r": "R", ".m": "Objective-C",
}


def scan(path: str, ext_filter: str = None) -> dict:
    stats = {"files": 0, "dirs": 0, "lines": 0, "bytes": 0, "blank": 0,
             "comment": 0, "code": 0, "by_lang": {}, "largest": [], "by_dir": {}}

    for root, dirs, files in os.walk(path):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        stats["dirs"] += len(dirs)
        rel_root = os.path.relpath(root, path)

        for f in files:
            ext = os.path.splitext(f)[1].lower()
            if ext_filter and ext != ext_filter:
                continue

            full = os.path.join(root, f)
            try:
                size = os.path.getsize(full)
            except OSError:
                continue

            stats["files"] += 1
            stats["bytes"] += size

            lang = LANG_MAP.get(ext, ext or "other")
            if lang not in stats["by_lang"]:
                stats["by_lang"][lang] = {"files": 0, "lines": 0, "code": 0, "blank": 0}

            stats["by_lang"][lang]["files"] += 1

            # Count lines
            try:
                with open(full, errors="ignore") as fh:
                    file_lines = 0
                    file_code = 0
                    file_blank = 0
                    for line in fh:
                        file_lines += 1
                        stripped = line.strip()
                        if not stripped:
                            file_blank += 1
                        elif stripped.startswith("#") or stripped.startswith("//") or stripped.startswith("--"):
                            stats["comment"] += 1
                        else:
                            file_code += 1
                    stats["lines"] += file_lines
                    stats["blank"] += file_blank
                    stats["code"] += file_code
                    stats["by_lang"][lang]["lines"] += file_lines
                    stats["by_lang"][lang]["code"] += file_code
                    stats["by_lang"][lang]["blank"] += file_blank

                    rel = os.path.relpath(full, path)
                    stats["largest"].append({"file": rel, "lines": file_lines, "bytes": size})
            except (OSError, UnicodeDecodeError):
                pass

    stats["largest"].sort(key=lambda x: -x["lines"])
    stats["largest"] = stats["largest"][:30]
    return stats


def print_report(stats: dict, top_n: int = 15):
    print(f"\n  📊 Codebase Statistics")
    print(f"  {'─' * 50}")
    print(f"  Files:      {stats['files']:,}")
    print(f"  Dirs:       {stats['dirs']:,}")
    size_mb = stats['bytes'] / 1024 / 1024
    print(f"  Size:       {size_mb:.1f} MB")
    print(f"  Lines:      {stats['lines']:,}")
    print(f"  Code:       {stats['code']:,}")
    print(f"  Blank:      {stats['blank']:,}")
    print(f"  Comments:   {stats['comment']:,}")

    if stats["by_lang"]:
        print(f"\n  By Language:")
        print(f"  {'Language':15s} {'Files':>6s} {'Lines':>8s} {'Code':>8s}")
        print(f"  {'─'*15} {'─'*6} {'─'*8} {'─'*8}")
        sorted_langs = sorted(stats["by_lang"].items(), key=lambda x: -x[1]["lines"])
        for lang, data in sorted_langs[:top_n]:
            print(f"  {lang:15s} {data['files']:>6d} {data['lines']:>8,d} {data['code']:>8,d}")

    if stats["largest"]:
        print(f"\n  Largest Files:")
        for f in stats["largest"][:10]:
            print(f"  {f['lines']:>7,d} lines  {f['file']}")


def main():
    p = argparse.ArgumentParser(description="Codebase statistics")
    p.add_argument("path", default=".")
    p.add_argument("--json", action="store_true")
    p.add_argument("--top", type=int, default=15)
    p.add_argument("--ext", help="Filter by extension")
    args = p.parse_args()

    stats = scan(args.path, args.ext)
    if args.json:
        print(json.dumps(stats, indent=2))
    else:
        print_report(stats, args.top)


if __name__ == "__main__":
    main()
