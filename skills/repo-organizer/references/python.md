# Python

## Contents
Choosing a layout / Rules worth keeping / What breaks on a move / Checks / Models to compare against

## Choosing a layout

**Library, or anything installed or published: `src/` layout.** Tests then run against the installed package, so packaging mistakes surface before users see them.
```
pyproject.toml
src/acme/  __init__.py  ...
tests/
```

**Application run in place: flat.** One importable package at the root. Switching a working app to `src/` means everyone must install it to run it, so do it only for a reason such as shipping a wheel.
```
pyproject.toml
acme/  __init__.py  __main__.py  ...
tests/
```

**A few scripts:** no package needed. Keep them in `scripts/` or at the root, named as verbs (`import_users.py`). When two scripts share code, that shared part is the first real module.

**Web API with several domains: by domain.**
```
app/
  main.py  config.py  database.py
  orders/   router.py  service.py  schemas.py  models.py
  users/    ...
```
With only two or three small domains, `routes/` plus a `models.py` is fine.

**Django:** each app is already a domain folder. Keep that shape. Renaming or moving an app is a data change, see below.

**Notebooks and data:** `notebooks/` for exploring, with reusable code moved into the package. Keep data out of git.

## Rules worth keeping

- `tests/` mirrors the package. Shared fixtures go in the nearest `conftest.py`.
- Keep `__init__.py` light. Heavy re-exports there are the usual cause of import cycles. Use it to define the public surface of a library.
- Absolute imports across packages. Relative ones inside a package are fine if the repo does that.
- One place for dependencies and tool config: `pyproject.toml`, if the project's tools allow it.
- No `sys.path` edits. If they exist, a proper package usually removes the need, so treat them as a finding.
- Never name a module after a standard library one (`logging.py`, `types.py`, `email.py`).

Enforce with `import-linter` or Ruff's `banned-api` rules.

## What breaks on a move

Python finds missing imports only when the line runs, so a clean start proves little. Look for:

- `mock.patch("pkg.mod.name")` strings, `importlib.import_module`, plugin lists
- `[project.scripts]` and other entry points, `python -m pkg.mod`, `uvicorn pkg.main:app`, gunicorn and Celery app paths
- **Celery task names**, which default to the module path. Queued tasks under the old name fail after deploy. Set `name=` explicitly first.
- **Django**: `INSTALLED_APPS`, app labels, migration history, content types and table names all derive from the app name. Set `label` and `db_table`, or leave the app where it is.
- **Pickles and joblib models**, which store the module path of each class. Moving the class makes old files unreadable unless the old path keeps an alias.
- **Alembic**: `env.py` must still import every model, or autogenerate will propose dropping tables
- `Path(__file__).parent.parent` style paths, which silently point somewhere else at a new depth
- package data settings, `testpaths`, coverage and mypy module lists
- `Dockerfile` `COPY` and `WORKDIR`

## Checks

Test suite, type checker if used, `python -m compileall`, and an import of every module, which catches what tests don't reach (skip modules that do work on import):
```bash
python -c "import pkgutil,importlib,PKG; [importlib.import_module(m.name) for m in pkgutil.walk_packages(PKG.__path__,'PKG.')]"
```
For a `src/` move, reinstall in editable mode first. A stale install can hide or invent failures.

## Models to compare against

- `pallets/flask`: `src/` layout library with `tests/`, `docs/`, `examples/`
- `zhanymkanov/fastapi-best-practices`: API organized by domain
- `fastapi/full-stack-fastapi-template`: backend and frontend in one repo
- `packaging.python.org`, "src layout vs flat layout": the official comparison
