# Deployment

The project deploys on Render from the committed blueprint, `render.yaml`, which
`server/tests/test_render_blueprint.py` holds to the settings loader and the `env.example` files.
The `render-side-project` skill covers changes to it, the database, the client-IP check and the
first deploy.

## Services

- `narrative-rogue-api`: the FastAPI server on the native `python` runtime, region Frankfurt. It
  installs from `server/requirements.txt` and then the package with `--no-deps`; `PYTHON_VERSION`
  copies `.python-version`. Health check: `/api/health`. Uvicorn's graceful shutdown is 20 s
  (`--timeout-graceful-shutdown`), inside Render's 30 s `maxShutdownDelaySeconds`.
- `narrative-rogue`: the client as a static site. It rewrites `/api/*` to the backend's public
  address and everything else to `index.html`; `NODE_VERSION` copies `.node-version`.

Secrets (`OPENAI_API_KEY`, `LANGSMITH_API_KEY`) and `LANGSMITH_TRACING` are
`sync: false`: Render asks for them once, when the blueprint is first created. A variable added to
the blueprint later is set by hand on the service's Environment page.

The backend's plain settings are in the blueprint too: among them `RUN_SPEND_CAP_USD` (`0.10`),
the dollars one run may spend on model calls before Set out is refused (`.context/development.md`,
"A live run"), and `RUNS_DIR` (`runs`, under the service's root), the run files' folder. The
blueprint must name it: the package is installed with `pip install .`, so its own default, found
from the source tree, would point into the virtualenv.

## Not yet deployed

> **TBD — owner:** the backend's `plan` is `free` as a placeholder (free services spin down when
> idle). Choose the plan before the first deploy.

Waiting for the first deploy, with the owner at Render's dashboard:

- The first-deploy checklist (`render-side-project`, `references/first-deploy-and-domain.md`),
  including correcting the rewrite's backend address if Render added a suffix to the service name.
- `autoDeployTrigger` is `checksPass`, but the repository has no CI yet; confirm what Render does
  with no checks.
- Uvicorn runs with `--no-proxy-headers`, so the app sees the scheme as `http`; the ASGI middleware
  in `render-side-project`'s `references/client-ip.md` sets it, and is added when the app first
  builds URLs or reads the visitor's address.
- The client-IP check, needed only if a quota or bot check ever uses the visitor's address (none
  is planned): the rewrite and the backend's own address must show the same hop count, or the
  client calls the backend directly (`references/client-ip.md`).

No database yet. When one is added it goes on the shared Postgres instance; its name, login,
connection limit, join date and data sensitivity are recorded here.

The first playable is local only: runs are files on the server's disk (`RUNS_DIR`, which a
Render instance loses on every deploy). A deployed game needs a database store in place of
`run/store.py`'s `RunStore` first. It needs no in-game spend gate, daily spend cut-off or
per-player quota: the owner caps spend in OpenAI's dashboard, and Set out keeps its cap per run
(`RUN_SPEND_CAP_USD`) (`concept/decisions.md`, "Access").
