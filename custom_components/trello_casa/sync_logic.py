from __future__ import annotations

from collections.abc import Mapping, Sequence

from .const import resolve_trello_member_id
from .models import BoardSnapshot, TrelloCard


def cards_for_list(snapshot: BoardSnapshot, list_id: str) -> tuple[TrelloCard, ...]:
    return tuple(card for card in snapshot.cards if card.id_list == list_id and not card.closed)


def todo_item_status(card: TrelloCard, list_id: str, done_list_id: str) -> str:
    return "completed" if list_id == done_list_id else "needs_action"


def completion_target_list(status: str, done_list_id: str) -> str | None:
    return done_list_id if status == "completed" else None


def removal_operation() -> str:
    return "archive"


def build_update_fields(
    summary: str | None = None,
    description: str | None = None,
    due: str | None = None,
) -> dict[str, str]:
    fields: dict[str, str] = {}
    if summary is not None:
        fields["name"] = summary
    if description is not None:
        fields["desc"] = description
    if due is not None:
        fields["due"] = due
    return fields


def assigned_member_ids(
    ha_user_id: str | None,
    explicit_member_ids: Sequence[str],
    member_map: Mapping[str, str],
) -> tuple[str, ...]:
    if explicit_member_ids:
        return tuple(explicit_member_ids)
    mapped_member_id = resolve_trello_member_id(ha_user_id, dict(member_map))
    return (mapped_member_id,) if mapped_member_id else ()

