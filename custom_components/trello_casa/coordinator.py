from __future__ import annotations

from datetime import datetime, timedelta, timezone
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import TrelloCasaApiError, TrelloCasaClient
from .const import (
    CONF_BOARD_ID,
    CONF_DONE_LIST_ID,
    CONF_MEMBER_MAP,
    CONF_SCAN_INTERVAL,
    DEFAULT_SCAN_INTERVAL_SECONDS,
)
from .models import BoardSnapshot, TrelloCard

_LOGGER = logging.getLogger(__name__)


class TrelloCasaCoordinator(DataUpdateCoordinator[BoardSnapshot]):
    def __init__(
        self, hass: HomeAssistant, entry: ConfigEntry, client: TrelloCasaClient
    ) -> None:
        self.entry = entry
        self.client = client
        self.board_id = entry.data[CONF_BOARD_ID]
        self.member_map: dict[str, str] = dict(entry.data.get(CONF_MEMBER_MAP, {}))
        self.done_list_id = entry.data.get(CONF_DONE_LIST_ID)
        self.last_error: TrelloCasaApiError | None = None
        self.pending_writes: dict[str, datetime] = {}
        interval = int(entry.data.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL_SECONDS))
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name="Trello Casa",
            update_interval=timedelta(seconds=interval),
            update_method=self._async_update_data,
            always_update=False,
        )

    async def _async_update_data(self) -> BoardSnapshot:
        try:
            snapshot = await self.client.async_get_board(self.board_id)
        except TrelloCasaApiError as err:
            self.last_error = err
            if self.data is not None:
                return self.data
            raise UpdateFailed("Could not update Trello Casa") from err
        self.last_error = None
        self._expire_pending_writes()
        if self.done_list_id is None:
            self.done_list_id = next(
                (item.id for item in snapshot.lists if item.name.casefold() == "done"),
                None,
            )
        return snapshot

    def _expire_pending_writes(self) -> None:
        cutoff = datetime.now(timezone.utc) - timedelta(seconds=15)
        self.pending_writes = {
            card_id: timestamp
            for card_id, timestamp in self.pending_writes.items()
            if timestamp > cutoff
        }

    def mark_pending(self, card: TrelloCard) -> None:
        self.pending_writes[card.id] = datetime.now(timezone.utc)

    async def async_sync(self) -> None:
        await self.async_request_refresh()

    async def async_create_card(
        self,
        *,
        list_id: str,
        name: str,
        description: str | None = None,
        due: str | None = None,
        member_ids: tuple[str, ...] = (),
    ) -> TrelloCard:
        card = await self.client.async_create_card(
            list_id=list_id,
            name=name,
            description=description,
            due=due,
            member_ids=member_ids,
        )
        self.mark_pending(card)
        await self.async_sync()
        return card

    async def async_update_card(self, card_id: str, fields: dict[str, Any]) -> TrelloCard:
        card = await self.client.async_update_card(card_id, fields)
        self.mark_pending(card)
        await self.async_sync()
        return card

    async def async_move_card(self, card_id: str, list_id: str) -> TrelloCard:
        card = await self.client.async_move_card(card_id, list_id)
        self.mark_pending(card)
        await self.async_sync()
        return card

    async def async_set_members(
        self, card_id: str, member_ids: tuple[str, ...]
    ) -> TrelloCard:
        card = await self.client.async_set_members(card_id, member_ids)
        self.mark_pending(card)
        await self.async_sync()
        return card

    async def async_archive_card(self, card_id: str) -> TrelloCard:
        card = await self.client.async_archive_card(card_id)
        self.mark_pending(card)
        await self.async_sync()
        return card

