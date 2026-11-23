from fastapi import FastAPI

from narrative_rogue.logging import setup_logging
from narrative_rogue.settings import get_settings

settings = get_settings()
setup_logging(settings.log_level)

app = FastAPI(title="Who Goes Through", version="0.1.0")


@app.get("/api/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
