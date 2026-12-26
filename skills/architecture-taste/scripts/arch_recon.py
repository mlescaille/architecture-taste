#!/usr/bin/env python3
"""Read-only architectural reconnaissance script for the architecture-taste skill.

Extracts structural topology, file-size distribution, dependency manifests,
test layout, and git refactor/deletion archaeology from one or more repositories.
Uses only the Python 3 standard library.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import statistics
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

SKIP_DIRS = {
    ".git",
    ".hg",
    ".svn",
    "node_modules",
    "bower_components",
    "dist",
    "build",
    "out",
    "target",
    ".next",
    ".nuxt",
    ".svelte-kit",
    ".turbo",
    ".vercel",
    ".wrangler",
    ".cache",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    "__pycache__",
    ".venv",
    "venv",
    "env",
    "vendor",
    "coverage",
    ".idea",
    ".vscode",
    "Pods",
    "DerivedData",
}

SOURCE_EXTS = {
    ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs",
    ".py", ".pyi",
    ".go",
    ".rs",
    ".java", ".kt", ".kts", ".scala",
    ".rb",
    ".php",
    ".cs", ".fs",
    ".c", ".cc", ".cpp", ".cxx", ".h", ".hpp",
    ".swift", ".m", ".mm",
    ".ex", ".exs", ".erl",
    ".zig", ".nim", ".odin",
    ".lua",
    ".sh", ".bash", ".zsh",
    ".sql",
    ".proto", ".graphql", ".gql",
    ".svelte", ".vue", ".astro",
}

MANIFEST_NAMES = {
    "package.json",
    "pnpm-workspace.yaml",
    "Cargo.toml",
    "go.mod",
    "pyproject.toml",
    "requirements.txt",
    "setup.py",
    "Gemfile",
    "composer.json",
    "pom.xml",
    "build.gradle",
    "build.gradle.kts",
    "Package.swift",
    "mix.exs",
    "wrangler.toml",
    "wrangler.json",
    "wrangler.jsonc",
    "Dockerfile",
    "docker-compose.yml",
    "docker-compose.yaml",
    "compose.yml",
    "compose.yaml",
    "Makefile",
    "justfile",
    "Taskfile.yml",
    "tsconfig.json",
    "biome.json",
    ".eslintrc.json",
    "eslint.config.js",
    "eslint.config.mjs",
}

DOC_PATTERNS = re.compile(
    r"^(README|ARCHITECTURE|ARCHITECTURE_TASTE|DESIGN|TASTE|AGENTS|GEMINI|CLAUDE|CONTRIBUTING|ADR.*)\.md$",
    re.IGNORECASE,
)

TASTE_COMMIT_RE = re.compile(
    r"\b(refactor|simplif\w*|remov\w*|delet\w*|inlin\w*|flatten\w*|replac\w*|migrat\w*|rewrit\w*|drop\w*|extract\w*|clean\s*up|cleanup|decoupl\w*|unif\w*|consolidat\w*|deprecat\w*)\b",
    re.IGNORECASE,
)

TEST_FILE_RE = re.compile(
    r"(\.(test|spec)\.[^.]+$|_test\.[^.]+$|^test_[^/]+\.py$|Test\.(java|kt|cs|swift)$)",
    re.IGNORECASE,
)


MAX_SOURCE_FILE_BYTES = 2 * 1024 * 1024


def count_lines(path: Path) -> int:
    try:
        if path.is_symlink() or path.stat().st_size > MAX_SOURCE_FILE_BYTES:
            return 0
        with path.open("rb") as f:
            data = f.read()
        if b"\x00" in data[:4096]:
            return 0
        return data.count(b"\n") + (1 if data and not data.endswith(b"\n") else 0)
    except OSError:
        return 0


def run_git(repo: Path, args: list[str], timeout: int = 15) -> str | None:
    try:
        proc = subprocess.run(
            ["git", "-C", str(repo), *args],
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        if proc.returncode != 0:
            return None
        return proc.stdout
    except (OSError, subprocess.TimeoutExpired):
        return None


def inspect_package_json(path: Path) -> dict[str, Any] | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, UnicodeDecodeError):
        return None
    if not isinstance(data, dict):
        return None
    raw_deps = data.get("dependencies")
    raw_dev_deps = data.get("devDependencies")
    deps = sorted(raw_deps.keys()) if isinstance(raw_deps, dict) else []
    dev_deps = sorted(raw_dev_deps.keys()) if isinstance(raw_dev_deps, dict) else []
    return {
        "name": data.get("name"),
        "type": data.get("type"),
        "workspaces": bool(data.get("workspaces")),
        "dep_count": len(deps),
        "dev_dep_count": len(dev_deps),
        "dependencies": deps[:40],
        "devDependencies": dev_deps[:30],
    }


def analyze_repo(repo_path: Path, max_commits: int) -> dict[str, Any]:
    repo = repo_path.resolve()
    if not repo.exists():
        return {"path": str(repo), "error": "Directory does not exist"}
    if not repo.is_dir():
        return {"path": str(repo), "error": "Path is not a directory"}

    manifests: list[str] = []
    docs: list[str] = []
    pkg_summaries: dict[str, Any] = {}
    dir_stats: dict[str, dict[str, int]] = defaultdict(lambda: {"files": 0, "loc": 0})
    ext_locs: dict[str, list[int]] = defaultdict(list)
    largest_files: list[tuple[int, str]] = []
    test_colocated = 0
    test_separate = 0
    total_source_files = 0
    total_source_loc = 0

    for root, dirs, files in os.walk(repo):
        rel_root = Path(root).relative_to(repo)
        # Filter skipped directories in-place
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and not (d.startswith(".") and d not in {".agents", ".agent", ".github"}))

        depth = len(rel_root.parts)
        for fname in files:
            fpath = Path(root) / fname
            rel_path = fpath.relative_to(repo)
            rel_str = rel_path.as_posix()

            if depth <= 2 and fname in MANIFEST_NAMES:
                manifests.append(rel_str)
                if fname == "package.json" and depth <= 1:
                    summary = inspect_package_json(fpath)
                    if summary:
                        pkg_summaries[rel_str] = summary

            if depth <= 3 and (DOC_PATTERNS.match(fname) or "adr" in rel_str.lower()):
                docs.append(rel_str)

            ext = fpath.suffix.lower()
            if ext not in SOURCE_EXTS:
                continue

            loc = count_lines(fpath)
            if loc == 0:
                continue

            total_source_files += 1
            total_source_loc += loc
            ext_locs[ext].append(loc)
            largest_files.append((loc, rel_str))

            # Directory bucket (top 2 levels)
            parts = rel_path.parts
            if len(parts) == 1:
                bucket = "(root)"
            elif len(parts) == 2:
                bucket = parts[0] + "/"
            else:
                bucket = f"{parts[0]}/{parts[1]}/"
            dir_stats[bucket]["files"] += 1
            dir_stats[bucket]["loc"] += loc

            # Test layout heuristic
            lower_parts = {p.lower() for p in parts[:-1]}
            if TEST_FILE_RE.search(fname) or lower_parts & {"test", "tests", "__tests__", "spec", "specs"}:
                if lower_parts & {"test", "tests", "__tests__", "spec", "specs"}:
                    test_separate += 1
                else:
                    test_colocated += 1

    largest_files.sort(reverse=True)
    all_locs = [loc for locs in ext_locs.values() for loc in locs]
    size_profile = {}
    if all_locs:
        sorted_locs = sorted(all_locs)
        p90_idx = min(len(sorted_locs) - 1, int(len(sorted_locs) * 0.9))
        size_profile = {
            "files": len(sorted_locs),
            "total_loc": total_source_loc,
            "median_loc": int(statistics.median(sorted_locs)),
            "p90_loc": sorted_locs[p90_idx],
            "max_loc": sorted_locs[-1],
        }

    ext_summary = []
    for ext, locs in sorted(ext_locs.items(), key=lambda kv: sum(kv[1]), reverse=True)[:10]:
        ext_summary.append({
            "ext": ext,
            "files": len(locs),
            "loc": sum(locs),
            "median": int(statistics.median(locs)),
        })

    top_dirs = [
        {"dir": d, "files": s["files"], "loc": s["loc"]}
        for d, s in sorted(dir_stats.items(), key=lambda kv: kv[1]["loc"], reverse=True)[:18]
    ]

    result: dict[str, Any] = {
        "name": repo.name,
        "path": str(repo),
        "manifests": sorted(manifests),
        "package_json": pkg_summaries,
        "docs": sorted(docs)[:25],
        "size_profile": size_profile,
        "languages": ext_summary,
        "topology": top_dirs,
        "largest_files": [{"loc": loc, "path": p} for loc, p in largest_files[:12]],
        "test_layout": {
            "colocated": test_colocated,
            "separate_test_dirs": test_separate,
        },
        "git": analyze_git(repo, max_commits),
    }
    return result


def analyze_git(repo: Path, max_commits: int) -> dict[str, Any] | None:
    inside = run_git(repo, ["rev-parse", "--is-inside-work-tree"])
    if not inside or inside.strip() != "true":
        return None

    total_commits_raw = run_git(repo, ["rev-list", "--count", "HEAD"])
    total_commits = int(total_commits_raw.strip()) if total_commits_raw and total_commits_raw.strip().isdigit() else 0
    if total_commits == 0:
        return {
            "total_commits": 0,
            "date_range": None,
            "top_churn_files": [],
            "taste_revealing_commits": [],
            "net_deletion_commits": [],
            "recent_change_shapes": [],
        }

    first_date = (run_git(repo, ["log", "--reverse", "--format=%cs", "-n", "1"]) or "").strip()
    latest_date = (run_git(repo, ["log", "--format=%cs", "-n", "1"]) or "").strip()
    date_range = f"{first_date}..{latest_date}" if first_date and latest_date else None

    log_raw = run_git(
        repo,
        [
            "log",
            "--no-merges",
            f"-n{max_commits}",
            "--format=COMMIT|%h|%cs|%s",
            "--numstat",
        ],
        timeout=25,
    )
    if not log_raw:
        return {"total_commits": total_commits, "date_range": date_range}

    churn: Counter[str] = Counter()
    taste_commits: list[dict[str, Any]] = []
    deletion_commits: list[dict[str, Any]] = []
    recent_shapes: list[dict[str, Any]] = []

    current: dict[str, Any] | None = None

    def flush(commit: dict[str, Any] | None) -> None:
        if not commit:
            return
        added = commit["added"]
        deleted = commit["deleted"]
        files = commit["files"]
        net = added - deleted
        top_dirs = sorted({f.split("/")[0] if "/" in f else "(root)" for f in files})
        entry = {
            "hash": commit["hash"],
            "date": commit["date"],
            "subject": commit["subject"],
            "files_changed": len(files),
            "added": added,
            "deleted": deleted,
            "net": net,
            "top_dirs": top_dirs[:6],
        }
        if TASTE_COMMIT_RE.search(commit["subject"]) and len(taste_commits) < 20:
            taste_commits.append(entry)
        if net <= -80 and deleted >= 100 and len(deletion_commits) < 12:
            deletion_commits.append(entry)
        if len(recent_shapes) < 12 and len(files) >= 2:
            recent_shapes.append(entry)

    for line in log_raw.splitlines():
        if line.startswith("COMMIT|"):
            flush(current)
            parts = line.split("|", 3)
            if len(parts) == 4:
                current = {
                    "hash": parts[1],
                    "date": parts[2],
                    "subject": parts[3],
                    "added": 0,
                    "deleted": 0,
                    "files": [],
                }
            else:
                current = None
        elif current is not None and "\t" in line:
            parts = line.split("\t", 2)
            if len(parts) == 3:
                a_str, d_str, fname = parts
                if a_str.isdigit():
                    current["added"] += int(a_str)
                if d_str.isdigit():
                    current["deleted"] += int(d_str)
                current["files"].append(fname)
                churn[fname] += 1

    flush(current)

    return {
        "total_commits": total_commits,
        "sampled_non_merge_commits": max_commits,
        "date_range": f"{first_date}..{latest_date}",
        "top_churn_files": [{"path": p, "touches": c} for p, c in churn.most_common(12)],
        "taste_revealing_commits": taste_commits,
        "net_deletion_commits": deletion_commits,
        "recent_change_shapes": recent_shapes,
    }


def render_markdown(reports: list[dict[str, Any]]) -> str:
    out: list[str] = []
    for r in reports:
        if "error" in r:
            out.append(f"# {r['path']}\n\n**Error**: {r['error']}\n")
            continue

        out.append(f"# Recon: `{r['name']}` (`{r['path']}`)\n")

        sp = r.get("size_profile") or {}
        if sp:
            out.append(
                f"- **Source Files**: {sp['files']} | **Total LOC**: {sp['total_loc']:,} "
                f"| **Median LOC**: {sp['median_loc']} | **P90 LOC**: {sp['p90_loc']} | **Max LOC**: {sp['max_loc']}"
            )
        tl = r["test_layout"]
        out.append(
            f"- **Test Layout**: colocated={tl['colocated']} files, separate test dirs={tl['separate_test_dirs']} files"
        )
        if r["manifests"]:
            out.append(f"- **Manifests & Configs**: {', '.join(f'`{m}`' for m in r['manifests'])}")
        if r["docs"]:
            out.append(f"- **Existing Docs / ADRs / Agent Files**: {', '.join(f'`{d}`' for d in r['docs'])}")
        out.append("")

        if r["package_json"]:
            out.append("## Package Dependencies (`package.json`)")
            for ppath, info in r["package_json"].items():
                out.append(
                    f"- `{ppath}` (prod: {info['dep_count']}, dev: {info['dev_dep_count']}, workspaces: {info['workspaces']})"
                )
                if info["dependencies"]:
                    out.append(f"  - Prod: {', '.join(f'`{d}`' for d in info['dependencies'])}")
                if info["devDependencies"]:
                    out.append(f"  - Dev: {', '.join(f'`{d}`' for d in info['devDependencies'])}")
            out.append("")

        if r["languages"]:
            out.append("## Languages (by LOC)")
            out.append("| Ext | Files | Total LOC | Median LOC |")
            out.append("| :--- | ---: | ---: | ---: |")
            for lang in r["languages"]:
                out.append(f"| `{lang['ext']}` | {lang['files']} | {lang['loc']:,} | {lang['median']} |")
            out.append("")

        if r["topology"]:
            out.append("## Directory Topology (Top 18 by LOC)")
            out.append("| Directory | Files | LOC |")
            out.append("| :--- | ---: | ---: |")
            for d in r["topology"]:
                out.append(f"| `{d['dir']}` | {d['files']} | {d['loc']:,} |")
            out.append("")

        if r["largest_files"]:
            out.append("## Largest Source Files (Kernel vs. God-File Check)")
            for f in r["largest_files"]:
                out.append(f"- `{f['path']}` ({f['loc']:,} LOC)")
            out.append("")

        g = r.get("git")
        if g:
            out.append("## Git Archaeology")
            out.append(f"- **Commits**: {g.get('total_commits')} total | **Span**: {g.get('date_range')}")
            if g.get("top_churn_files"):
                out.append("\n### Highest Churn Files (Recent Window)")
                for item in g["top_churn_files"]:
                    out.append(f"- `{item['path']}` ({item['touches']} touches)")
            if g.get("taste_revealing_commits"):
                out.append("\n### Taste-Revealing Commits (Refactor / Simplify / Remove / Migrate)")
                for c in g["taste_revealing_commits"]:
                    out.append(
                        f"- `{c['hash']}` ({c['date']}) {c['subject']} "
                        f"[+{c['added']}/-{c['deleted']}, {c['files_changed']} files]"
                    )
            if g.get("net_deletion_commits"):
                out.append("\n### Net-Deletion Commits (What Authors Tore Out)")
                for c in g["net_deletion_commits"]:
                    out.append(
                        f"- `{c['hash']}` ({c['date']}) {c['subject']} "
                        f"[net {c['net']}, -{c['deleted']} lines]"
                    )
            if g.get("recent_change_shapes"):
                out.append("\n### Recent Multi-File Change Shapes (Slice vs. Layer Fan-Out)")
                for c in g["recent_change_shapes"]:
                    dirs_str = ", ".join(c["top_dirs"])
                    out.append(
                        f"- `{c['hash']}` ({c['date']}) {c['subject']}: "
                        f"{c['files_changed']} files across [{dirs_str}]"
                    )
            out.append("")
        out.append("---\n")

    return "\n".join(out)


def main() -> int:
    parser = argparse.ArgumentParser(description="Architectural reconnaissance for taste extraction.")
    parser.add_argument(
        "--repo",
        action="append",
        required=True,
        help="Path to a repository directory (repeatable for multi-repo synthesis).",
    )
    parser.add_argument(
        "--max-commits",
        type=int,
        default=250,
        help="Maximum non-merge git commits to scan per repo (default: 250).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        dest="as_json",
        help="Emit raw JSON instead of Markdown.",
    )
    args = parser.parse_args()
    if args.max_commits < 1:
        parser.error("--max-commits must be at least 1")

    reports = [analyze_repo(Path(p), args.max_commits) for p in args.repo]
    if args.as_json:
        print(json.dumps(reports, indent=2))
    else:
        print(render_markdown(reports))
    return 0


if __name__ == "__main__":
    sys.exit(main())
