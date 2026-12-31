# Logging Conventions

## Setup

Loguru replaces Python's stdlib `logging`. Configuration lives in a `logging.py` module and is called once at import time from the app entrypoint.

- **`LOG_LEVEL`** env var controls the minimum level (default: `DEBUG`). It is read in `settings.py` like every other variable and passed in as `setup_logging(settings.log_level)`; `logging.py` never reads the environment itself.
- stdlib logging (uvicorn, third-party libraries) is intercepted and routed through Loguru via `InterceptHandler`.
- Tracebacks print no variable values (`diagnose=False`), since those can be the database's address or an API key. Keep that on any sink you add.
- `psycopg` logs from WARNING up; its pool otherwise writes several lines per store call. The run store does not log its loads and saves either, an exception to "Where to add logs" below.
- `httpx`, `httpcore` and `httpcore2` log from WARNING up: at DEBUG the last two can log a header with its value, which is ntfy's token (the owner's alerts) or OpenAI's key (its SDK). For the same reason `alerts/owner.py` logs a failure as its HTTP status or the error's class only, never its text or traceback, an exception to "Exception logging" below; `api/app.py` does the same where the alerts' table fails, since a database's error can quote parts of its address.

## Rules

### Import

Always use Loguru's global logger:

```python
from loguru import logger
```

Never use `import logging` or `logging.getLogger(__name__)` in application code.

### Format strings

Use `{}` style (Loguru's default), not `%s` or f-strings:

```python
# Good
logger.info("Loaded {} characters", count)

# Bad — stdlib style
logger.info("Loaded %d characters", count)

# Bad — f-string (evaluates eagerly, even if level is filtered)
logger.info(f"Loaded {count} characters")
```

### Log levels

| Level | Use for |
|-------|---------|
| `DEBUG` | Step-by-step tracing: entering a function, loading a file, intermediate state |
| `INFO` | Milestones: request started/completed, record counts, cost summaries |
| `WARNING` | Recoverable problems: failed retries, parse fallbacks, skipped steps |
| `ERROR` | Unrecoverable problems caught at a boundary (API route handler) |

### Exception logging

When catching exceptions, include the traceback. The one exception is a failure the code expects and has a
name for, such as a model call that timed out and is tried again: there the traceback says nothing the
message doesn't, so log the message alone.

```python
# In an except block where execution continues (warning-level):
except Exception:
    logger.opt(exception=True).warning("Something failed, using fallback")

# In an except block that re-raises or is terminal (error-level):
except Exception:
    logger.exception("Step failed for item {}", item_id)
    raise
```

Never use `exc_info=True` — that's a stdlib keyword. Loguru uses `logger.opt(exception=True)` or `logger.exception()`.

Never use bare `except Exception: pass` — always log a warning at minimum.

### Where to add logs

- **Before external calls** (APIs, databases, LLMs): `logger.debug` with label and key params
- **After external calls**: `logger.info` with result summary (counts, status)
- **Pipeline steps**: `logger.debug` when starting, `logger.info` when complete
- **API error boundaries**: `logger.exception` before raising HTTPException
