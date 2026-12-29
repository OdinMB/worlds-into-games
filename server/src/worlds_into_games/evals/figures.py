"""How the bake-off's printed and written reports show a figure: seconds and dollars, with `n/a`
for one that is unknown."""

__all__ = ["seconds", "usd"]


def seconds(value: float | None) -> str:
    """Seconds to a tenth, as `2.5s`."""
    return "n/a" if value is None else f"{value:.1f}s"


def usd(value: float | None, places: int = 4) -> str:
    """Dollars to `places` decimals, as `$0.1234`."""
    return "n/a" if value is None else f"${value:.{places}f}"
