from __future__ import annotations

DOMAIN = "trello_casa"
NAME = "Trello Casa"
API_BASE = "https://api.trello.com/1"
DEFAULT_SCAN_INTERVAL_SECONDS = 120

CONF_API_KEY = "api_key"
CONF_TOKEN = "token"
CONF_BOARD_ID = "board_id"
CONF_MEMBER_MAP = "member_map"
CONF_SCAN_INTERVAL = "scan_interval"
CONF_DONE_LIST_ID = "done_list_id"

SERVICE_CREATE_CARD = "create_card"
SERVICE_UPDATE_CARD = "update_card"
SERVICE_MOVE_CARD = "move_card"
SERVICE_ASSIGN_CARD = "assign_card"
SERVICE_ARCHIVE_CARD = "archive_card"
SERVICE_SYNC = "sync"


def resolve_trello_member_id(
    ha_user_id: str | None, member_map: dict[str, str]
) -> str | None:
    """Return the Trello member mapped to an HA user, if any."""
    if not ha_user_id:
        return None
    return member_map.get(ha_user_id)

