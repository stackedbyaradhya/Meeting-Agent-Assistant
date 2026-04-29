from __future__ import annotations

import httpx


async def create_google_event(access_token: str, payload: dict) -> dict:
    headers = {"Authorization": f"Bearer {access_token}"}
    async with httpx.AsyncClient(timeout=20) as client:
        response = await client.post(
            "https://www.googleapis.com/calendar/v3/calendars/primary/events",
            json=payload,
            headers=headers,
        )
    if response.status_code >= 400:
        raise ValueError(f"Google Calendar API error: {response.status_code}")
    data = response.json()
    return {"provider": "google_calendar", "event_id": data.get("id"), "link": data.get("htmlLink")}
