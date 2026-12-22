#!/usr/bin/env python3
"""Tests for repo_map.py. Run: python3 skills/repo-organizer/scripts/tests/run.py"""
import os
import subprocess
import sys
import tempfile
import unittest

SCRIPT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "repo_map.py")


class RepoMap(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = os.path.join(tmp.name, "repo")
        self.moves = os.path.join(tmp.name, "moves.tsv")
        os.mkdir(self.repo)
        self.git("init", "-q")

    def git(self, *args):
        subprocess.run(["git", "-C", self.repo, "-c", "user.name=t", "-c", "user.email=t@example.com",
                        "-c", "commit.gpgsign=false", *args], check=True, stdout=subprocess.DEVNULL)

    def write(self, files):
        for path, text in files.items():
            full = os.path.join(self.repo, path)
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, "w", encoding="utf-8") as fh:
                fh.write(text)

    def run_script(self, *args):
        p = subprocess.run([sys.executable, "-I", SCRIPT, *args], stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, universal_newlines=True)
        self.assertEqual(p.returncode, 0, p.stdout)
        return p.stdout

    def planned(self, files, *moves):
        self.write(files)
        with open(self.moves, "w", encoding="utf-8") as fh:
            fh.writelines(f"{a}\t{b}\n" for a, b in moves)
        return self.run_script("refs", self.repo, "--moves", self.moves)

    def section(self, title):
        out = self.run_script("survey", self.repo)
        return out.split("## " + title, 1)[1].split("\n## ")[0]

    def test_finds_references_across_file_types(self):
        out = self.planned({
            "scripts/backup.sh": "#!/bin/sh\n",
            "README.md": "See [backup](scripts/backup.sh)\n",
            "crontab.txt": "0 3 * * * /opt/app/scripts/backup.sh\n",
            "api/main.py": "from api import orders\n",
            "api/orders.py": "x = 1\n",
            "tests/test_a.py": "p = 'api.orders.x'\n",
            "compose.yaml": "services: {a: {build: ./api}}\n",
        }, ("scripts/backup.sh", "ops/backup.sh"), ("api", "services/api"))
        self.assertIn("3 file moves.", out)
        for f in ("README.md\n", "crontab.txt\n", "tests/test_a.py\n", "compose.yaml\n"):
            self.assertIn(f, out)

    def test_since_reports_only_unfixed_references(self):
        self.write({"lib/a.ts": "export const a = 1\n", "one.ts": 'import "./lib/a"\n',
                    "two.ts": 'import "./lib/a"\n'})
        self.git("add", "-A")
        self.git("commit", "-qm", "x")
        self.git("mv", "lib/a.ts", "a.ts")
        self.write({"one.ts": 'import "./a"\n'})
        out = self.run_script("refs", self.repo, "--since", "HEAD")
        self.assertIn("two.ts", out)
        self.assertNotIn("one.ts", out)

    def test_surviving_folder_does_not_hide_a_moved_index(self):
        out = self.planned({"utils/index.ts": "", "utils/other.ts": "", "main.ts": 'import { x } from "./utils"\n'},
                           ("utils/index.ts", "shared/index.ts"))
        self.assertIn("1 references would break", out)

    def test_trailing_slash_import_counts_once(self):
        out = self.planned({"lib/index.ts": "", "main.ts": 'import { x } from "./lib/"\n'}, ("lib", "src/lib"))
        self.assertIn("1 references would break", out)

    def test_relative_import_does_not_fall_back_to_root(self):
        out = self.planned({"src/utils.ts": "", "utils.ts": "", "src/main.ts": 'import { x } from "./utils"\n'},
                           ("src/utils.ts", "src/shared.ts"))
        self.assertIn("1 references would break", out)

    def test_js_name_resolves_to_ts_source(self):
        out = self.planned({"utils.ts": "", "main.ts": 'import { x } from "./utils.js"\n'}, ("utils.ts", "shared.ts"))
        self.assertIn("1 references would break", out)

    def test_mock_and_alias_paths(self):
        out = self.planned({"web/src/lib/a.ts": "", "web/src/b.ts": 'vi.mock("@/lib/a")\n',
                            "web/src/c.ts": 'jest.mock("./lib/a")\n'}, ("web/src/lib/a.ts", "web/src/a.ts"))
        self.assertIn("2 references would break", out)

    def test_python_relative_imports(self):
        out = self.planned({"pkg/__init__.py": "", "pkg/a.py": "", "pkg/b.py": "from .a import x\n",
                            "pkg/c.py": "from . import a, b\n", "pkg/d.py": "from .b import y\n"},
                           ("pkg/a.py", "pkg/z.py"))
        self.assertIn("2 references would break", out)

    def test_references_that_survive_are_quiet(self):
        out = self.planned({"pkg/a.ts": "", "pkg/b.ts": 'import "./a"\n'}, ("pkg", "lib/pkg"))
        self.assertIn("0 references would break", out)

    def test_tsconfig_strings_survive_trailing_comma_cleanup(self):
        self.write({"tsconfig.json": '{ // note\n "compilerOptions": {"baseUrl": ".",'
                                     ' "paths": {"@/*": ["./a,}b/*",]},}}\n',
                    "a,}b/x.ts": "", "main.ts": 'import "@/x"\n'})
        self.assertIn("none found", self.section("Local imports that do not resolve"))
        self.assertIn("a,}b/x.ts", self.section("Most imported files"))

    def test_survey_finds_cycles_and_writes_nothing(self):
        self.write({"a.py": "import b\n", "b.py": "import a\n"})
        self.git("add", "-A")
        self.git("commit", "-qm", "x")
        self.assertIn("a.py <-> b.py", self.section("Import cycles"))
        left = subprocess.run(["git", "-C", self.repo, "status", "--porcelain"], stdout=subprocess.PIPE)
        self.assertEqual(left.stdout, b"")


if __name__ == "__main__":
    unittest.main()
