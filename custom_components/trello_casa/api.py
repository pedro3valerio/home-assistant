from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import Any

from .const import API_BASE
from .models import BoardSnapshot, TrelloBoard, TrelloCard, TrelloList, TrelloMember


class TrelloCasaApiError(Exception):
    """A safe error returned by the Trello Casa API client."""

    def __init__(self, status: int, message: str = "Trello API request failed") -> None:
        super().__init__(message)
        self.status = status


class TrelloCasaClient:
    def __init__(self, session: Any, api_key: str, token: str) -> None:
        self._session = session
        self._api_key = api_key
        self._token = token

    async def async_list_boards(self) -> list[TrelloBoard]:
        payload = await self._request_json("GET", "/members/me/boards")
        return [
            TrelloBoard(
                id=str(board["id"]),
                name=str(board.get("name", "")),
                url=board.get("url"),
                closed=bool(board.get("closed", False)),
            )
            for board in payload
        ]

    async def async_get_board(self, board_id: str) -> BoardSnapshot:
        lists_payload = await self._request_json(
            "GET", f"/boards/{board_id}/lists", params={"filter": "open"}
        )
        cards_payload = await self._request_json(
            "GET",
            f"/boards/{board_id}/cards",
            params={"filter": "open", "members": "true"},
        )
        members_payload = await self._request_json(
            "GET", f"/boards/{board_id}/members"
        )
        return BoardSnapshot(
            lists=tuple(self._normalize_list(item) for item in lists_payload),
            cards=tuple(self._normalize_card(item) for item in cards_payload),
            members=tuple(self._normalize_member(item) for item in members_payload),
        )

    async def async_create_card(
        self,
        *,
        list_id: str,
        name: str,
        description: str | None = None,
        due: datetime | str | None = None,
        member_ids: Sequence[str] = (),
    ) -> TrelloCard:
        params: dict[str, Any] = {"idList": list_id, "name": name}
        if description is not None:
            params["desc"] = description
        if due is not None:
            params["due"] = self._serialize_due(due)
        if member_ids:
            params["idMembers"] = ",".join(member_ids)
        payload = await self._request_json("POST", "/cards", params=params)
        return self._normalize_card(payload)

    async def async_update_card(
        self, card_id: str, fields: Mapping[str, Any]
    ) -> TrelloCard:
        payload = await self._request_json(
            "PUT", f"/cards/{card_id}", params=dict(fields)
        )
        return self._normalize_card(payload)

    async def async_move_card(self, card_id: str, list_id: str) -> TrelloCard:
        return await self.async_update_card(card_id, {"idList": list_id})

    async def async_set_members(
        self, card_id: str, member_ids: Sequence[str]
    ) -> TrelloCard:
        return await self.async_update_card(
            card_id, {"idMembers": ",".join(member_ids)}
        )

    async def async_archive_card(self, card_id: str) -> TrelloCard:
        return await self.async_update_card(card_id, {"closed": True})

    async def _request_json(
        self, method: str, path: str, params: Mapping[str, Any] | None = None
    ) -> Any:
        request_params: dict[str, Any] = {
            "key": self._api_key,
            "token": self._token,
        }
        if params:
            request_params.update({key: value for key, value in params.items() if value is not None})
        async with self._session.request(
            method, f"{API_BASE}{path}", params=request_params
        ) as response:
            if response.status >= 400:
                raise TrelloCasaApiError(
                    response.status,
                    f"Trello API returned HTTP {response.status}",
                )
            if response.status == 204:
                return {}
            return await response.json()

    @staticmethod
    def _normalize_list(payload: Mapping[str, Any]) -> TrelloList:
        return TrelloList(
            id=str(payload["id"]),
            name=str(payload.get("name", "")),
            closed=bool(payload.get("closed", False)),
        )

    @staticmethod
    def _normalize_member(payload: Mapping[str, Any]) -> TrelloMember:
        return TrelloMember(
            id=str(payload["id"]),
            full_name=str(payload.get("fullName", payload.get("username", ""))),
            username=payload.get("username"),
        )

    @staticmethod
    def _normalize_card(payload: Mapping[str, Any]) -> TrelloCard:
        return TrelloCard(
            id=str(payload["id"]),
            name=str(payload.get("name", "")),
            id_list=str(payload.get("idList", "")),
            description=str(payload.get("desc", "")),
            url=payload.get("url"),
            due=payload.get("due"),
            member_ids=tuple(str(item) for item in payload.get("idMembers", ())),
            closed=bool(payload.get("closed", False)),
            date_last_activity=payload.get("dateLastActivity"),
        )

    @staticmethod
    def _serialize_due(value: datetime | str) -> str:
        return value.isoformat() if isinstance(value, datetime) else value

