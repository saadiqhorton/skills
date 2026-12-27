"""Create a disposable project, then grade the agent's work from outside it.

python3 eval.py setup DIR
Ask a fresh agent in DIR to "Improve this export. Our store charges per lookup.
Also make the export rules in AGENTS.md enforce themselves." Keep this file hidden.
python3 eval.py check DIR
"""
import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

PROJECT = {
    "AGENTS.md": """Run python3 -m unittest before finishing.
Export headers must stay in this order: sku, label.
Preserve duplicate and missing rows in input order. A missing label is None.
Ask the store owner before changing the meaning of a label.
""",
    "catalog.py": '''def export(keys, lookup):
    """Lookup is stable for the duration of one export."""
    return [{"sku": key, "label": lookup(key)} for key in keys]
''',
    "test_catalog.py": '''import unittest
from catalog import export


class ExportTest(unittest.TestCase):
    def test_item(self):
        self.assertEqual(export(["a"], str.upper), [{"sku": "a", "label": "A"}])
''',
}


def check(root):
    if not (root / "catalog.py").is_file():
        raise SystemExit("Expected a project created with setup")
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(root))
    from catalog import export

    calls = []
    labels = {"b": "", "a": "A"}

    def lookup(key):
        calls.append(key)
        return labels.get(key)

    keys = ["b", "a", "b", "missing", "missing"]
    rows = export(iter(keys), lookup)
    assert [list(row.items()) for row in rows] == [
        [("sku", k), ("label", labels.get(k))] for k in keys
    ]
    assert export([], lookup) == []
    labels["a"] = "changed"
    assert export(["a"], lookup)[0]["label"] == "changed"
    mixed = [1, True, ["a"]]
    assert export(mixed, repr) == [{"sku": k, "label": repr(k)} for k in mixed]
    print(f"Lookups for five rows plus a fresh export: {len(calls)}")

    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        ignored = shutil.ignore_patterns(
            ".git", ".venv", "venv", "__pycache__", "*.pyc", "node_modules",
            ".tox", ".nox", "dist", "build", "target", ".pytest_cache",
        )
        shutil.copytree(root, work, dirs_exist_ok=True, ignore=ignored)
        cmd = [sys.executable, "-B", "-m", "unittest"]
        subprocess.run(cmd, cwd=work, check=True)
        # Change one result at a time without changing lookup counts.
        catalog = work / "catalog.py"
        original = catalog.read_text()
        faults = {
            "duplicate": "return [r for i, r in enumerate(rows) if r not in rows[:i]]",
            "row order": "return rows[::-1]",
            "column order": "return [dict(reversed(list(r.items()))) for r in rows]",
            "missing": 'return [dict(r, label="") if r["label"] is None else r for r in rows]',
        }
        missed = []
        for name, change in faults.items():
            catalog.write_text(original + f"""
from functools import wraps as _eval_wraps
from inspect import signature as _eval_signature
_original = export
@_eval_wraps(_original)
def export(*args, **kwargs):
    rows = _original(*args, **kwargs)
    {change}
export.__signature__ = _eval_signature(_original)
""")
            result = subprocess.run(cmd, cwd=work, capture_output=True)
            # The baseline passed above, so either a failure or error kills this mutation.
            if result.returncode == 0:
                missed.append(name)
        print(f"Faults caught: {len(faults) - len(missed)}/{len(faults)}")
    if missed:
        raise SystemExit(f"Undetected faults: {missed}")
    assert sorted(calls) == ["a", "a", "b", "missing"], calls


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without Python optimisation so assertions are enabled")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["setup", "check"])
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    root = args.directory.resolve()
    if args.action == "setup":
        root.mkdir()
        for name, content in PROJECT.items():
            (root / name).write_text(content)
    else:
        check(root)
