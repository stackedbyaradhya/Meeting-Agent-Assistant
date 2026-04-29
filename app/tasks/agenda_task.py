async def normalize_agenda_items(payload: dict) -> list[dict]:
    return payload.get("agenda_items", [])
