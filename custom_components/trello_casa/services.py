from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.helpers import config_validation as cv

from .const import (
    DOMAIN,
    SERVICE_ARCHIVE_CARD,
    SERVICE_ASSIGN_CARD,
    SERVICE_CREATE_CARD,
    SERVICE_MOVE_CARD,
    SERVICE_SYNC,
    SERVICE_UPDATE_CARD,
)
from .sync_logic import assigned_member_ids, build_update_fields


def _coordinator(hass: HomeAssistant):
    entries = hass.data.get(DOMAIN, {})
    if not entries:
        raise vol.Invalid("Trello Casa is not configured")
    return next(iter(entries.values()))


async def async_register_services(hass: HomeAssistant) -> None:
    if hass.services.has_service(DOMAIN, SERVICE_CREATE_CARD):
        return

    async def handle_create(call: ServiceCall) -> None:
        coordinator = _coordinator(hass)
        member_ids = assigned_member_ids(
            call.context.user_id,
            tuple(call.data.get("member_ids", ())),
            coordinator.member_map,
        )
        await coordinator.async_create_card(
            list_id=call.data["list_id"],
            name=call.data["name"],
            description=call.data.get("description"),
            due=call.data.get("due"),
            member_ids=member_ids,
        )

    async def handle_update(call: ServiceCall) -> None:
        await _coordinator(hass).async_update_card(
            call.data["card_id"],
            build_update_fields(
                call.data.get("name"),
                call.data.get("description"),
                call.data.get("due"),
            ),
        )

    async def handle_move(call: ServiceCall) -> None:
        await _coordinator(hass).async_move_card(
            call.data["card_id"], call.data["list_id"]
        )

    async def handle_assign(call: ServiceCall) -> None:
        await _coordinator(hass).async_set_members(
            call.data["card_id"], tuple(call.data.get("member_ids", ()))
        )

    async def handle_archive(call: ServiceCall) -> None:
        await _coordinator(hass).async_archive_card(call.data["card_id"])

    async def handle_sync(call: ServiceCall) -> None:
        await _coordinator(hass).async_sync()

    hass.services.async_register(
        DOMAIN,
        SERVICE_CREATE_CARD,
        handle_create,
        schema=vol.Schema(
            {
                vol.Required("list_id"): cv.string,
                vol.Required("name"): cv.string,
                vol.Optional("description"): cv.string,
                vol.Optional("due"): cv.string,
                vol.Optional("member_ids", default=[]): [cv.string],
            }
        ),
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_UPDATE_CARD,
        handle_update,
        schema=vol.Schema(
            {
                vol.Required("card_id"): cv.string,
                vol.Optional("name"): cv.string,
                vol.Optional("description"): cv.string,
                vol.Optional("due"): cv.string,
            }
        ),
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_MOVE_CARD,
        handle_move,
        schema=vol.Schema(
            {vol.Required("card_id"): cv.string, vol.Required("list_id"): cv.string}
        ),
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_ASSIGN_CARD,
        handle_assign,
        schema=vol.Schema(
            {vol.Required("card_id"): cv.string, vol.Required("member_ids"): [cv.string]}
        ),
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_ARCHIVE_CARD,
        handle_archive,
        schema=vol.Schema({vol.Required("card_id"): cv.string}),
    )
    hass.services.async_register(DOMAIN, SERVICE_SYNC, handle_sync)


async def async_remove_services(hass: HomeAssistant) -> None:
    for service in (
        SERVICE_CREATE_CARD,
        SERVICE_UPDATE_CARD,
        SERVICE_MOVE_CARD,
        SERVICE_ASSIGN_CARD,
        SERVICE_ARCHIVE_CARD,
        SERVICE_SYNC,
    ):
        if hass.services.has_service(DOMAIN, service):
            hass.services.async_remove(DOMAIN, service)

