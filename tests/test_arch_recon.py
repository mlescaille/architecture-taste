"""Unit tests for skills/architecture-taste/scripts/arch_recon.py."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT_PATH = REPO_ROOT / "skills" / "architecture-taste" / "scripts" / "arch_recon.py"


def _run_cmd(args: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        args,
        cwd=str(cwd) if cwd else None,
        capture_output=True,
        text=True,
        check=True,
    )


class ArchReconTests(unittest.TestCase):
    def test_non_git_repo_topology_packages_and_tests(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "sample-app"
            (root / "src" / "core").mkdir(parents=True)
            (root / "tests").mkdir(parents=True)
            (root / "node_modules" / "ignored").mkdir(parents=True)

            (root / "package.json").write_text(
                json.dumps(
                    {
                        "name": "sample-app",
                        "type": "module",
                        "dependencies": {"zod": "^3.24.0"},
                        "devDependencies": {"vitest": "^3.0.0"},
                    }
                ),
                encoding="utf-8",
            )
            (root / "ARCHITECTURE.md").write_text("# Arch\n", encoding="utf-8")
            (root / "src" / "core" / "engine.ts").write_text(
                "\n".join(f"export const x{i} = {i};" for i in range(40)) + "\n",
                encoding="utf-8",
            )
            (root / "src" / "core" / "engine.test.ts").write_text(
                "export const t = true;\n", encoding="utf-8"
            )
            (root / "tests" / "integration.test.ts").write_text(
                "export const itest = true;\n", encoding="utf-8"
            )
            # Must be ignored by SKIP_DIRS
            (root / "node_modules" / "ignored" / "big.js").write_text(
                "\n".join("const a = 1;" for _ in range(500)) + "\n",
                encoding="utf-8",
            )

            proc = _run_cmd([sys.executable, str(SCRIPT_PATH), "--repo", str(root), "--json"])
            reports = json.loads(proc.stdout)
            self.assertEqual(len(reports), 1)
            r = reports[0]
            self.assertEqual(r["name"], "sample-app")
            self.assertIsNone(r["git"])
            self.assertEqual(r["size_profile"]["files"], 3)
            self.assertEqual(r["test_layout"]["colocated"], 1)
            self.assertEqual(r["test_layout"]["separate_test_dirs"], 1)
            self.assertIn("package.json", r["package_json"])
            self.assertEqual(r["package_json"]["package.json"]["dependencies"], ["zod"])
            self.assertIn("ARCHITECTURE.md", r["docs"])

    def test_git_archaeology_detects_refactors_and_net_deletions(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "git-app"
            (root / "src").mkdir(parents=True)
            _run_cmd(["git", "init", "-b", "main"], cwd=root)
            _run_cmd(["git", "config", "user.email", "test@example.com"], cwd=root)
            _run_cmd(["git", "config", "user.name", "Tester"], cwd=root)

            big_file = root / "src" / "legacy.py"
            big_file.write_text("\n".join(f"v_{i} = {i}" for i in range(160)) + "\n", encoding="utf-8")
            (root / "src" / "core.py").write_text("def run():\n    return 1\n", encoding="utf-8")
            _run_cmd(["git", "add", "."], cwd=root)
            _run_cmd(["git", "commit", "-m", "Initial commit"], cwd=root)

            # Taste-revealing refactor + net-deletion commit
            big_file.write_text("v_0 = 0\n", encoding="utf-8")
            (root / "src" / "core.py").write_text("def run():\n    return 2\n", encoding="utf-8")
            _run_cmd(["git", "add", "."], cwd=root)
            _run_cmd(["git", "commit", "-m", "Refactor: simplify legacy layer and remove wrappers"], cwd=root)

            proc = _run_cmd([sys.executable, str(SCRIPT_PATH), "--repo", str(root), "--json"])
            r = json.loads(proc.stdout)[0]
            git = r["git"]
            self.assertIsNotNone(git)
            self.assertEqual(git["total_commits"], 2)
            self.assertEqual(len(git["taste_revealing_commits"]), 1)
            self.assertIn("simplify legacy layer", git["taste_revealing_commits"][0]["subject"])
            self.assertEqual(len(git["net_deletion_commits"]), 1)
            self.assertLessEqual(git["net_deletion_commits"][0]["net"], -100)

    def test_multi_repo_markdown_and_missing_dir_handling(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ok_dir = Path(tmp) / "ok"
            ok_dir.mkdir()
            (ok_dir / "main.py").write_text("print('hi')\n", encoding="utf-8")
            missing_dir = Path(tmp) / "does-not-exist"

            proc = _run_cmd(
                [
                    sys.executable,
                    str(SCRIPT_PATH),
                    "--repo",
                    str(ok_dir),
                    "--repo",
                    str(missing_dir),
                ]
            )
            self.assertIn("# Recon: `ok`", proc.stdout)
            self.assertIn("Directory does not exist", proc.stdout)


if __name__ == "__main__":
    unittest.main()
