"""The base every view the API sends derives from: a frozen model, so a projection cannot change
once built. The `views` package and `rest_views.py` both build on it, so neither imports the
other's base (ADR-0021)."""

from pydantic import BaseModel, ConfigDict

__all__ = ["View"]


class View(BaseModel):
    model_config = ConfigDict(frozen=True)
