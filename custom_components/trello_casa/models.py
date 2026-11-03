from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class TrelloBoard:
    id: str
    name: str
    url: str | None = None
    closed: bool = False


@dataclass(frozen=True)
class TrelloList:
    id: str
    name: str
    closed: bool = False


@dataclass(frozen=True)
class TrelloMember:
    id: str
    full_name: str
    username: str | None = None


@dataclass(frozen=True)
class TrelloCard:
    id: str
    name: str
    id_list: str
    description: str = ""
    url: str | None = None
    due: str | None = None
    member_ids: tuple[str, ...] = ()
    closed: bool = False
    date_last_activity: str | None = None


@dataclass(frozen=True)
class BoardSnapshot:
    lists: tuple[TrelloList, ...]
    cards: tuple[TrelloCard, ...]
    members: tuple[TrelloMember, ...]

