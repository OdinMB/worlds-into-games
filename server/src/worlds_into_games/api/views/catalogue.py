"""The catalogue: what the player sees anyway, the crew, items, stances, rites and customs. Pieces
travel by id elsewhere; the client names them from here."""

from worlds_into_games.api.view_base import View
from worlds_into_games.content.library import Content
from worlds_into_games.content.models import CrewMember, Trait

__all__ = [
    "CatalogueView",
    "CrewMemberView",
    "PieceView",
    "TraitView",
    "catalogue_view",
    "trait_view",
]


class TraitView(View):
    id: str
    name: str
    gift: str
    cost: str


class CrewMemberView(View):
    """A member of the roster to pick from, with the item they bring to a run (ADR-0037)."""

    id: str
    name: str
    old_trade: str
    history: str
    picture: str
    traits: tuple[TraitView, ...]
    starting_item: str


class PieceView(View):
    """An item, stance, rite or custom; stances have no picture."""

    id: str
    name: str
    description: str
    picture: str | None = None


class CatalogueView(View):
    crew: tuple[CrewMemberView, ...]
    items: tuple[PieceView, ...]
    stances: tuple[PieceView, ...]
    rites: tuple[PieceView, ...]
    customs: tuple[PieceView, ...]


def catalogue_view(content: Content) -> CatalogueView:
    return CatalogueView(
        crew=tuple(_crew_member(member) for member in content.crew.values()),
        items=tuple(
            PieceView(id=i.id, name=i.name, description=i.description, picture=i.picture.id)
            for i in content.items.values()
        ),
        stances=tuple(
            PieceView(id=s.id, name=s.name, description=s.description)
            for s in content.stances.values()
        ),
        rites=tuple(
            PieceView(id=r.id, name=r.name, description=r.description, picture=r.picture.id)
            for r in content.rites.values()
        ),
        customs=tuple(
            PieceView(id=c.id, name=c.name, description=c.description, picture=c.picture.id)
            for c in content.customs.values()
        ),
    )


def _crew_member(member: CrewMember) -> CrewMemberView:
    return CrewMemberView(
        id=member.id,
        name=member.name,
        old_trade=member.old_trade,
        history=member.history,
        picture=member.picture.id,
        traits=tuple(trait_view(trait) for trait in member.traits),
        starting_item=member.starting_item,
    )


def trait_view(trait: Trait) -> TraitView:
    """A trait as the player reads it, in the roster and as a member's scar alike."""
    return TraitView(id=trait.id, name=trait.name, gift=trait.gift, cost=trait.cost)
