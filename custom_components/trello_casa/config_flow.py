from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.config_entries import CONN_CLASS_CLOUD_POLL, ConfigFlowResult
from homeassistant.helpers import aiohttp_client, selector

from .api import TrelloCasaApiError, TrelloCasaClient
from .const import (
    CONF_API_KEY,
    CONF_BOARD_ID,
    CONF_MEMBER_MAP,
    CONF_SCAN_INTERVAL,
    CONF_TOKEN,
    DEFAULT_SCAN_INTERVAL_SECONDS,
    DOMAIN,
)
from .models import BoardSnapshot, TrelloBoard


class TrelloCasaConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1
    CONNECTION_CLASS = CONN_CLASS_CLOUD_POLL

    def __init__(self) -> None:
        self._api_key: str | None = None
        self._token: str | None = None
        self._boards: list[TrelloBoard] = []
        self._snapshot: BoardSnapshot | None = None
        self._selected_board_id: str | None = None

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            self._api_key = user_input[CONF_API_KEY].strip()
            self._token = user_input[CONF_TOKEN].strip()
            client = self._client
            try:
                self._boards = await client.async_list_boards()
            except TrelloCasaApiError:
                errors["base"] = "auth_error"
            else:
                if not self._boards:
                    errors["base"] = "no_boards"
                else:
                    return await self.async_step_board()

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_API_KEY): str,
                    vol.Required(CONF_TOKEN): selector.TextSelector(
                        selector.TextSelectorConfig(
                            type=selector.TextSelectorType.PASSWORD
                        )
                    ),
                }
            ),
            errors=errors,
        )

    async def async_step_board(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        board_by_id = {board.id: board for board in self._boards}
        default_board = next(
            (board.id for board in self._boards if board.name.casefold() == "casa"),
            self._boards[0].id,
        )
        if user_input is not None:
            board_id = user_input[CONF_BOARD_ID]
            if board_id not in board_by_id:
                errors["base"] = "invalid_board"
            else:
                self._selected_board_id = board_id
                try:
                    self._snapshot = await self._client.async_get_board(board_id)
                except TrelloCasaApiError:
                    errors["base"] = "cannot_connect"
                else:
                    await self.async_set_unique_id(f"trello_casa_{board_id}")
                    self._abort_if_unique_id_configured()
                    return await self.async_step_mapping()

        return self.async_show_form(
            step_id="board",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_BOARD_ID, default=default_board): vol.In(
                        {board.id: board.name for board in self._boards}
                    )
                }
            ),
            errors=errors,
        )

    async def async_step_mapping(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        assert self._snapshot is not None
        users = await self.hass.auth.async_get_users()
        user_options = {"": "Não atribuir automaticamente"}
        user_options.update(
            {
                user.id: user.name
                for user in users
                if not user.system_generated and user.is_active
            }
        )
        mapping_schema: dict[Any, Any] = {}
        for member in self._snapshot.members:
            mapping_schema[vol.Optional(f"ha_user_{member.id}", default="")] = vol.In(
                user_options
            )

        if user_input is not None:
            member_map: dict[str, str] = {}
            for member in self._snapshot.members:
                ha_user_id = user_input.get(f"ha_user_{member.id}")
                if ha_user_id:
                    if ha_user_id in member_map:
                        return self.async_show_form(
                            step_id="mapping",
                            data_schema=vol.Schema(mapping_schema),
                            errors={"base": "duplicate_user"},
                        )
                    member_map[ha_user_id] = member.id
            return self.async_create_entry(
                title="Trello Casa",
                data={
                    CONF_API_KEY: self._api_key,
                    CONF_TOKEN: self._token,
                    CONF_BOARD_ID: self._board_id,
                    CONF_MEMBER_MAP: member_map,
                    CONF_SCAN_INTERVAL: DEFAULT_SCAN_INTERVAL_SECONDS,
                },
            )

        return self.async_show_form(
            step_id="mapping", data_schema=vol.Schema(mapping_schema)
        )

    @property
    def _client(self) -> TrelloCasaClient:
        return TrelloCasaClient(
            aiohttp_client.async_get_clientsession(self.hass),
            self._api_key or "",
            self._token or "",
        )

    @property
    def _board_id(self) -> str:
        assert self._selected_board_id is not None
        return self._selected_board_id

