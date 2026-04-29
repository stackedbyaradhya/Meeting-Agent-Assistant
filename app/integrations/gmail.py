from __future__ import annotations

import base64

import httpx


async def send_email(access_token: str, to: str, subject: str, body: str) -> dict:
    mime = f"To: {to}\r\nSubject: {subject}\r\nContent-Type: text/plain; charset=utf-8\r\n\r\n{body}"
    raw = base64.urlsafe_b64encode(mime.encode("utf-8")).decode("utf-8")
    headers = {"Authorization": f"Bearer {access_token}"}
    async with httpx.AsyncClient(timeout=20) as client:
        response = await client.post(
            "https://gmail.googleapis.com/gmail/v1/users/me/messages/send",
            json={"raw": raw},
            headers=headers,
        )
    if response.status_code >= 400:
        raise ValueError(f"Gmail API error: {response.status_code}")
    data = response.json()
    return {"provider": "gmail", "message_id": data.get("id"), "status": "sent"}
