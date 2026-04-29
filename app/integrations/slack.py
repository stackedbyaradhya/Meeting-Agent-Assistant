from __future__ import annotations

import httpx


async def send_slack_message(bot_token: str, channel: str, message: str) -> dict:
    headers = {"Authorization": f"Bearer {bot_token}"}
    payload = {"channel": channel, "text": message}
    async with httpx.AsyncClient(timeout=20) as client:
        response = await client.post(
            "https://slack.com/api/chat.postMessage",
            json=payload,
            headers=headers,
        )
    data = response.json()
    if response.status_code >= 400 or not data.get("ok"):
        raise ValueError(f"Slack API error: {data.get('error', response.status_code)}")
    return {"provider": "slack", "channel": channel, "status": "sent", "ts": data.get("ts")}
