"""What the player may see of the content and of a run: the only projection of either into a
response or a telling's event (ADR-0021).

- `catalogue`: what the player sees anyway, the crew, items, stances, rites and customs.
- `run`: the run as it stands, the road ahead and the History. It is the one home of the gate
  for what a threshold hides, not yet crossed or crossed (ADR-0021, ADR-0031, ADR-0036): the
  road's rolled parts, clues and rumours are projected there and nowhere else.
- `telling`: a telling's events, its aftermath, and a crossed threshold read again.

The resting places are projected in `api.rest_views`, which `run` builds on. Import from this
package; the modules are its layout.
"""

from worlds_into_games.api.views.catalogue import CatalogueView, catalogue_view
from worlds_into_games.api.views.run import RunView, ThresholdView, run_view
from worlds_into_games.api.views.telling import (
    AftermathView,
    PastView,
    part_event,
    past_view,
    told_event,
    untold_event,
)

__all__ = [
    "AftermathView",
    "CatalogueView",
    "PastView",
    "RunView",
    "ThresholdView",
    "catalogue_view",
    "part_event",
    "past_view",
    "run_view",
    "told_event",
    "untold_event",
]
