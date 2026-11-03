from __future__ import annotations

from datetime import date, datetime
from typing import Any

from homeassistant.components.todo import (
    TodoItem,
    TodoItemStatus,
    TodoListEntity,
    TodoListEntityFeature,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util.dt import parse_datetime

from .coordinator import TrelloCasaCoordinator
from .const import DOMAIN
from .models import TrelloCard, TrelloList
from .sync_logic import build_update_fields, cards_for_list, completion_target_list


class TrelloCasaTodoListEntity(
    CoordinatorEntity[TrelloCasaCoordinator], TodoListEntity
):
    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_supported_features = (
        TodoListEntityFeature.CREATE_TODO_ITEM
        | TodoListEntityFeature.DELETE_TODO_ITEM
        | TodoListEntityFeature.UPDATE_TODO_ITEM
        | TodoListEntityFeature.SET_DUE_DATETIME_ON_ITEM
        | TodoListEntityFeature.SET_DESCRIPTION_ON_ITEM
    )

    def __init__(self, coordinator: TrelloCasaCoordinator, trello_list: TrelloList) -> None:
        super().__init__(coordinator)
        self._list_id = trello_list.id
        self._list_name = trello_list.name
        self._attr_name = trello_list.name
        self._attr_unique_id = f"{coordinator.entry.entry_id}_{trello_list.id}"

    @property
    def available(self) -> bool:
        return super().available and self.coordinator.last_error is None

    @property
    def todo_items(self) -> list[TodoItem]:
        snapshot = self.coordinator.data
        if snapshot is None:
            return []
        done_list_id = self.coordinator.done_list_id or ""
        return [self._todo_item(card, done_list_id) for card in cards_for_list(snapshot, self._list_id)]

    def _todo_item(self, card: TrelloCard, done_list_id: str) -> TodoItem:
        due = parse_datetime(card.due) if card.due else None
        completed = parse_datetime(card.date_last_activity) if self._list_id == done_list_id else None
        return TodoItem(
            summary=card.name,
            uid=card.id,
            status=(
                TodoItemStatus.COMPLETED
                if self._list_id == done_list_id
                else TodoItemStatus.NEEDS_ACTION
            ),
            due=due,
            description=card.description,
            completed=completed,
        )

    async def async_create_todo_item(self, item: TodoItem) -> None:
        await self.coordinator.async_create_card(
            list_id=self._list_id,
            name=item.summary or "Sem título",
            description=item.description,
            due=_serialize_due(item.due),
        )

    async def async_update_todo_item(self, item: TodoItem) -> None:
        if item.uid is None:
            return
        fields = build_update_fields(
            item.summary,
            item.description,
            _serialize_due(item.due),
        )
        if fields:
            await self.coordinator.async_update_card(item.uid, fields)
        target_list = completion_target_list(
            item.status.value if item.status else "needs_action",
            self.coordinator.done_list_id or "",
        )
        if target_list and target_list != self._list_id:
            await self.coordinator.async_move_card(item.uid, target_list)

    async def async_delete_todo_items(self, uids: list[str]) -> None:
        for uid in uids:
            await self.coordinator.async_archive_card(uid)


def _serialize_due(value: date | datetime | None) -> str | None:
    return value.isoformat() if value else None


async def async_setup_entities(
    coordinator: TrelloCasaCoordinator, async_add_entities: AddEntitiesCallback
) -> None:
    if coordinator.data is None:
        await coordinator.async_config_entry_first_refresh()
    async_add_entities(
        TrelloCasaTodoListEntity(coordinator, trello_list)
        for trello_list in coordinator.data.lists
    )


async def async_setup_entry(
    hass: HomeAssistant, entry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: TrelloCasaCoordinator = hass.data[DOMAIN][entry.entry_id]
    await async_setup_entities(coordinator, async_add_entities)

