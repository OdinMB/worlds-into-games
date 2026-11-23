# Development commands

The commands most sessions need (install, dev servers, tests, lint) are in `CLAUDE.md`. These are
the rest. All run from the repository root; on Unix replace `server/venv/Scripts/` with
`server/venv/bin/`.

## Server

```bash
server/venv/Scripts/pyright server/src                                            # type check
server/venv/Scripts/ruff check --fix server/src server/tests                      # lint + autofix
```

### First-time setup

```bash
python -m venv server/venv                     # the Python in .python-version
server/venv/Scripts/pip install pip-tools
server/venv/Scripts/pip install -r server/requirements-dev.txt
server/venv/Scripts/pip install --no-deps -e server
```

### Adding or updating a dependency

`server/pyproject.toml` keeps `>=` ranges; installs come from the pinned lock files. Add the
dependency to `pyproject.toml`, then recompile the runtime lock first and constrain the dev lock to
it, and reinstall:

```bash
server/venv/Scripts/pip-compile -q -o server/requirements.txt server/pyproject.toml
server/venv/Scripts/pip-compile -q --extra dev -c server/requirements.txt -o server/requirements-dev.txt server/pyproject.toml
server/venv/Scripts/pip install -r server/requirements-dev.txt
server/venv/Scripts/pip install --no-deps -e server
```

pip-compile resolves for the platform it runs on. A lock compiled on Windows carries `colorama`
and `win32-setctime`, which install harmlessly on Linux, and leaves out `uvloop`, so Render runs
uvicorn on the standard asyncio loop.

## Client

```bash
npm run client:typecheck    # TypeScript only
npm run client:build        # TypeScript check + production build into client/dist
```

`client/package-lock.json` is the lock; a clean install from it is `npm --prefix client ci`.

`vitest` is on 5.x rather than the scaffold's 4.x: with `^4.1.0`, npm 10.9 crashed while
resolving vitest's optional peers (`Cannot read properties of null (reading 'edgesOut')`). The
test script passes `--passWithNoTests` until the client has its first test.
